"""Independent interpreter for the board-game corpus and its private trace assertions.

No imports from RuleBreak. A rejected attempt is reported with the entire position
unchanged. All effects read the same snapshot. Only curated scalar syntax is supported.
"""

import ast
import itertools
import operator
from copy import deepcopy
from functools import lru_cache

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Not: operator.not_,
}


@lru_cache(maxsize=8192)
def tree(source):
    return ast.parse(source.strip(), mode="eval").body


def expression(source, values):
    if type(source) is not str:
        return source

    def walk(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return {"false": False, "true": True, **values}[node.id]
        if isinstance(node, ast.BoolOp):
            parts = (walk(v) for v in node.values)
            return all(parts) if isinstance(node.op, ast.And) else any(parts)
        if isinstance(node, ast.UnaryOp):
            return OPS[type(node.op)](walk(node.operand))
        if isinstance(node, ast.BinOp):
            result = OPS[type(node.op)](walk(node.left), walk(node.right))
            if not -(2**31) <= result < 2**31:
                raise OverflowError
            return result
        if isinstance(node, ast.Compare):
            left = walk(node.left)
            for op, right in zip(node.ops, node.comparators, strict=True):
                following = walk(right)
                if not OPS[type(op)](left, following):
                    return False
                left = following
            return True
        raise ValueError(f"Unsupported oracle expression {source}")

    return walk(tree(source))


def inside(value, domain):
    if domain.get("type") == "enum":
        return value in domain["values"]
    if domain.get("type") == "bool":
        return type(value) is bool
    return type(value) is int and domain["min"] <= value <= domain["max"]


def move(raw, default):
    if isinstance(raw, str):
        return {"action": raw, "actor": default, "params": {}}
    return {"actor": default, "params": {}, **raw}


class Reference:
    def __init__(self, model):
        self.model = model
        self.actions = {a["id"]: a for a in model["actions"]}
        self.default = model["actors"][0]
        self.initial = {}
        for actor in model["actors"]:
            self.initial[actor] = {
                **{k: v["initial"] for k, v in model["state"].items()},
                **{k: v["initial"] for k, v in model["contribution"].items()},
                "reward": model["reward"]["initial"],
            }

    def grounded(self):
        for action in self.actions.values():
            params = action.get("params", {})
            options = []
            for domain in params.values():
                if domain["type"] == "int":
                    options.append(range(domain["min"], domain["max"] + 1))
                elif domain["type"] == "bool":
                    options.append((False, True))
                else:
                    options.append(domain["values"])
            for args in itertools.product(*options):
                for actor in action.get("actors") or self.model["actors"]:
                    yield {
                        "actor": actor,
                        "action": action["id"],
                        "params": dict(zip(params, args, strict=True)),
                    }

    def step(self, position, raw):
        movement = move(raw, self.default)
        actor, params = movement["actor"], movement["params"]
        rule = self.actions.get(movement["action"])
        if not rule or actor not in (rule.get("actors") or self.model["actors"]):
            return position, False
        if params.keys() != rule.get("params", {}).keys() or any(
            not inside(v, rule["params"][k]) for k, v in params.items()
        ):
            return position, False
        before = position[actor]
        env = {**before, **params}
        new = dict(before)
        try:
            if expression(self.model.get("terminal", False), before) or not expression(
                rule.get("guard", True), env
            ):
                return position, False
            for effect in rule["effects"]:
                if not expression(effect.get("if", True), env):
                    continue
                if "set" in effect:
                    k = effect["set"]
                    new[k] = expression(effect["value"], env)
                    if not inside(new[k], self.model["state"][k]):
                        return position, False
                elif "add_reward" in effect:
                    new["reward"] += expression(effect["add_reward"], env)
                else:
                    delta = expression(effect["value"], env)
                    if delta < 0:
                        return position, False
                    new[effect["add_contribution"]] += delta
        except OverflowError:
            return position, False
        for k, d in {
            "reward": self.model["reward"],
            **self.model["contribution"],
        }.items():
            if not inside(new[k], d):
                return position, False
        after = deepcopy(position)
        after[actor] = new
        for k, field in self.model["state"].items():
            if field.get("scope") == "shared":
                for row in after.values():
                    row[k] = new[k]
        return after, True

    def replay(self, moves):
        position = self.initial
        states = [position]
        decisions = []
        for action in moves:
            position, ok = self.step(position, action)
            decisions.append(ok)
            states.append(position)
        return states, decisions

    def assertions(self, moves):
        states, decisions = self.replay(moves)
        last = move(moves[-1], self.default) if moves else move("", self.default)
        actor = last["actor"]
        row = states[-1][actor]
        terminal = all(
            expression(self.model.get("terminal", False), v)
            for v in states[-1].values()
        )
        return {
            **row,
            **{
                f"prev_{k}": v
                for k, v in states[max(0, len(states) - 2)][actor].items()
            },
            "action": last["action"],
            "steps": len(moves),
            "allowed": decisions[-1] if decisions else False,
            "terminal": terminal,
            "deadlock": not terminal
            and not any(self.step(states[-1], m)[1] for m in self.grounded()),
            "cycle": bool(decisions and decisions[-1] and states[-1] in states[:-1]),
        }

    def check(self, moves, assertion):
        return bool(expression(assertion, self.assertions(moves)))
