"""Observe all aligned fields through explicitly required and permitted edition differences."""

from __future__ import annotations

from dataclasses import dataclass

from rulebreak.dsl.expressions import Scalar
from rulebreak.dsl.schema import ContributionEffect, RewardEffect, in_domain
from rulebreak.engine import Engine, Snapshot, State, Step

from .board_reference import ReferenceCheck
from .board_types import Kind, World, precise, rule_locations
from .semantic_types import ActorView, SemanticRequest, SemanticWitness


@dataclass(frozen=True)
class _Input:
    key: str
    candidate: str
    reference: str
    actor: str
    reference_actor: str
    shared: bool

    def observed(self, view: ActorView, name: str) -> Scalar:
        if self.key == "reward":
            return view.reward
        if self.key.startswith("contribution."):
            return view.contribution[name]
        return view.state[name]


def _position(engine: Engine, rows: dict[str, Snapshot], shared_actor: str) -> State:
    return State(
        engine.compiled.digest,
        tuple(rows[shared_actor]["state"][f] for f in engine.shared_names),
        tuple(
            tuple(rows[a]["state"][f] for f in engine.local_names)
            for a in engine.actors
        ),
        tuple(rows[a]["reward"] for a in engine.actors),
        tuple(
            tuple(rows[a]["contribution"][f] for f in engine.contribution_names)
            for a in engine.actors
        ),
    )


class EditionCheck(ReferenceCheck):
    def __init__(self, candidate: Engine, reference: Engine, request: SemanticRequest):
        super().__init__(candidate, reference, request.alignment)
        self.required = set(request.reference_policy.required)
        self.allowed = set(request.reference_policy.allowed)
        self.related: dict[str, list[str]] = {}
        self.c_actions = {a.id: a for a in self.c.model.actions}
        self.r_actions = {a.id: a for a in self.r.model.actions}
        observables = (
            {"*", "permission", "terminal", "reward", "outcome"}
            | {"state." + x for x in self.fields}
            | {"contribution." + x for x in self.ledger}
        )
        if (self.required | self.allowed) - observables:
            raise ValueError(
                "Edition policy names an unknown observable. Use reference-side field names."
            )

        self.r_actor = {ac: ar for ar, ac in self.actors.items()}
        expr = self.c.compiled.expressions
        self.terminal_reads = expr[("terminal",)].refs
        self.global_reads = frozenset(
            name
            for i in range(len(self.c.model.outcomes))
            for name in expr[("outcomes", i, "when")].refs
        )
        self.same_finish = (
            self.c.model.outcomes == self.r.model.outcomes
            and expr[("terminal",)].key
            == self.r.compiled.expressions[("terminal",)].key
        )
        self.guard_reads = {
            a.id: expr[("actions", i, "guard")].refs
            for i, a in enumerate(self.c.model.actions)
        }
        self.effect_reads = {}
        for i, action in enumerate(self.c.model.actions):
            reads: set[str] = set()
            for j, effect in enumerate(action.effects):
                path = ("actions", i, "effects", j)
                key = "add_reward" if isinstance(effect, RewardEffect) else "value"
                reads.update(expr[(*path, "if")].refs | expr[(*path, key)].refs)
                if isinstance(effect, RewardEffect):
                    reads.add("reward")
                elif isinstance(effect, ContributionEffect):
                    reads.add(effect.add_contribution)
            self.effect_reads[action.id] = reads
        observables_by_name = {
            **{cf: "state." + rf for rf, cf in self.fields.items()},
            **{cf: "contribution." + rf for rf, cf in self.ledger.items()},
            "reward": "reward",
        }

        def mandated_names(names: frozenset[str] | set[str]) -> set[str]:
            return {
                key
                for n in names
                if (key := observables_by_name.get(n)) and self.mandated(key)
            }

        # A folded label has no path or parameters. Fix its explanatory fields
        # across all choices, using the earliest admission stage with required
        # inputs. Alternative subsets retain their own witness and context.
        self.finish_keys = mandated_names(self.terminal_reads | self.global_reads)
        self.admission_keys = {
            a.id: self.finish_keys
            or mandated_names(self.guard_reads[a.id] - a.params.keys())
            or mandated_names(self.effect_reads[a.id] - a.params.keys())
            for a in self.c.model.actions
        }

    def swapped_inputs(
        self,
        cs: State,
        rs: State,
        actor: str,
        reads: frozenset[str] | None,
        required_only: bool,
    ) -> tuple[State, State, list[_Input]] | None:
        candidate = {a: self.c.snapshot(cs, a) for a in self.c.actors}
        reference = {a: self.r.snapshot(rs, a) for a in self.r.actors}
        changed = []
        for ar, ac in self.actors.items():
            left, right = candidate[ac], reference[ar]
            names = (
                (reads | self.global_reads if ac == actor else self.global_reads)
                if reads is not None
                else None
            )
            for group, mapping in (
                ("state", self.fields),
                ("contribution", self.ledger),
            ):
                for rf, cf in mapping.items():
                    key = f"{group}.{rf}"
                    if (names is not None and cf not in names) or (
                        required_only and not self.mandated(key)
                    ):
                        continue
                    shared = cf in self.c.shared_names
                    if shared and ac != actor:
                        continue
                    if group == "state":
                        cv, rv = left["state"][cf], right["state"][rf]
                        cd, rd = self.c.model.state[cf], self.r.model.state[rf]
                        if cd.scope != rd.scope:
                            return None
                        if precise(cv) == precise(rv):
                            continue
                        if not in_domain(rv, cd) or not in_domain(cv, rd):
                            return None
                        left["state"][cf], right["state"][rf] = rv, cv
                    else:
                        cnum, rnum = left["contribution"][cf], right["contribution"][rf]
                        if cnum == rnum:
                            continue
                        cb, rb = (
                            self.c.model.contribution[cf],
                            self.r.model.contribution[rf],
                        )
                        if not (cb.min <= rnum <= cb.max and rb.min <= cnum <= rb.max):
                            return None
                        left["contribution"][cf], right["contribution"][rf] = rnum, cnum
                    changed.append(_Input(key, cf, rf, ac, ar, shared))
            if (names is None or "reward" in names) and (
                not required_only or self.mandated("reward")
            ):
                cnum, rnum = left["reward"], right["reward"]
                if cnum != rnum:
                    cb, rb = self.c.model.reward, self.r.model.reward
                    if not (cb.min <= rnum <= cb.max and rb.min <= cnum <= rb.max):
                        return None
                    left["reward"], right["reward"] = rnum, cnum
                    changed.append(_Input("reward", "reward", "reward", ac, ar, False))
        if not changed:
            return None
        return (
            _position(self.c, candidate, actor),
            _position(self.r, reference, self.r_actor[actor]),
            changed,
        )

    def mandated(self, key: str) -> bool:
        return key not in self.allowed and (
            key in self.required or "*" in self.required
        )

    def decision_inputs(
        self,
        w: SemanticWitness,
        cs: State,
        rs: State,
        cm: Step | None,
        rm: Step | None,
        *,
        required_only: bool,
    ) -> list[_Input]:
        """Interchange decision inputs at this instant and check both editions' decisions."""
        if (
            w.kind not in {"permission", "terminal"}
            or not w.observed.get("edition_requirement")
            or not self.same_finish
        ):
            return []
        reads = self.terminal_reads
        if w.kind == "permission":
            assert cm and rm
            ca, ra = (
                self.c_actions.get(cm.move.action),
                self.r_actions.get(rm.move.action),
            )
            if ca is None or ra is None:
                return []
            denied = rm if cm.allowed else cm
            if denied.reason in {"TERMINAL", "GUARD_FALSE"}:
                if (ca.guard, ca.params, ca.actors) != (ra.guard, ra.params, ra.actors):
                    return []
                if denied.reason == "GUARD_FALSE":
                    reads |= self.guard_reads[ca.id] - ca.params.keys()
            elif (
                denied.reason in {"OUT_OF_RANGE", "NEGATIVE_CONTRIBUTION"} and ca == ra
            ):
                reads |= (
                    self.guard_reads[ca.id] | self.effect_reads[ca.id]
                ) - ca.params.keys()
            else:
                return []
        if not reads and not self.global_reads:
            return []
        keys = (
            self.admission_keys[cm.move.action]
            if w.kind == "permission" and cm
            else self.finish_keys
        )
        if required_only and not keys:
            return []
        swapped = self.swapped_inputs(cs, rs, w.actor, reads, required_only)
        if swapped is None:
            return []
        c, r, fields = swapped
        if required_only:
            if keys != {f.key for f in fields}:
                return []
            # A full required projection must also reproduce the decision. A
            # partial substitution can explain a witness even when other
            # edition values are incompatible, but cannot subsume that witness.
            full = self.swapped_inputs(cs, rs, w.actor, None, True)
            if full is None or not self.reverses(w, full[0], full[1], cm, rm):
                return []
        return fields if self.reverses(w, c, r, cm, rm) else []

    def reverses(
        self, w: SemanticWitness, c: State, r: State, cm: Step | None, rm: Step | None
    ) -> bool:
        try:
            if w.kind == "terminal":
                return (
                    self.c.terminal(c, w.actor),
                    self.r.terminal(r, self.r_actor[w.actor]),
                ) == (w.expected, w.actual)
            assert cm and rm
            a, b = self.c.step(c, cm.move), self.r.step(r, rm.move)
            return (a.reason, b.reason) == (rm.reason, cm.reason)
        except ValueError:
            return False

    def record_downstream(
        self, w: SemanticWitness, cs: State, rs: State, cm: Step | None, rm: Step | None
    ) -> bool:
        fields = self.decision_inputs(w, cs, rs, cm, rm, required_only=True)
        if not fields:
            return False
        label = f"terminal[{w.actor}]"
        if w.kind == "permission":
            assert cm is not None
            label = f"permission[{w.actor}.{cm.move.action}]"
        keys = sorted({f.key for f in fields})
        self.related.setdefault(label, keys)
        return True

    def context(
        self, w: SemanticWitness, steps: tuple[Step, ...], ref_steps: tuple[Step, ...]
    ) -> dict[str, int]:
        """Date the current run of divergent inputs on this retained witness."""
        if w.kind not in {"permission", "terminal"} or not w.observed.get(
            "edition_requirement"
        ):
            return {}
        cm = steps[-1] if steps else None
        rm = ref_steps[-1] if ref_steps else None
        last = len(steps)
        cs, rs = self.c.initial, self.r.initial
        if cm and rm:
            cs, rs = cm.after, rm.after
            if w.kind == "permission":
                cs, rs = cm.before, rm.before
                last -= 1
        fields = self.decision_inputs(w, cs, rs, cm, rm, required_only=False)
        result = {}
        for f in fields:
            start = last
            while start:
                # The pre-state of move N is the observed state at prefix N-1.
                a = w.trace[start - 1].before[f.actor]
                b = w.reference_trace[start - 1].before[f.reference_actor]
                if precise(f.observed(a, f.candidate)) == precise(
                    f.observed(b, f.reference)
                ):
                    break
                start -= 1
            key = f.key if f.shared else f"{f.key}[{f.reference_actor}]"
            result[key] = start
        return result

    def difference(
        self,
        kind: Kind,
        rfield: str | None,
        cfield: str | None,
        actor: str,
        expected: Scalar,
        actual: Scalar,
        cm: Step | None,
        rm: Step | None,
    ) -> SemanticWitness | None:
        key = f"{kind}.{rfield}" if rfield is not None else kind
        if key in self.allowed or precise(expected) == precise(actual):
            return None
        required = self.mandated(key)
        return SemanticWitness(
            kind=kind,
            property_id=key,
            actor=actor,
            expected=expected,
            actual=actual,
            basis="reference",
            source="required edition observable"
            if required
            else "edition difference awaiting confirmation",
            observed={
                "edition_requirement": required,
                **(
                    {"candidate_reason": cm.reason, "reference_reason": rm.reason}
                    if cm and rm
                    else {}
                ),
            },
            locations=rule_locations(self.c, "candidate", cm, kind, cfield, actor)
            + rule_locations(
                self.r,
                "reference",
                rm,
                kind,
                rfield,
                next(ar for ar, ac in self.actors.items() if ac == actor),
            ),
        )

    def compare(
        self, world: World, cm: Step | None, rm: Step | None
    ) -> list[SemanticWitness]:
        cstate, rstate, _ = world
        assert rstate is not None
        out = []
        self.coverage["states"] += 1
        for ar, ac in sorted(self.actors.items()):
            cs, rs = self.c.snapshot(cstate, ac), self.r.snapshot(rstate, ar)
            rows: list[tuple[Kind, str | None, str | None, Scalar, Scalar]] = [
                ("reward", None, None, rs["reward"], cs["reward"]),
                (
                    "terminal",
                    None,
                    None,
                    self.r.terminal(rstate, ar),
                    self.c.terminal(cstate, ac),
                ),
            ]
            if self.c.model.outcomes or self.r.model.outcomes:
                rows.append(
                    (
                        "outcome",
                        None,
                        None,
                        self.r.outcome(rstate, ar) or "undecided",
                        self.c.outcome(cstate, ac) or "undecided",
                    )
                )
            rows.extend(
                ("state", r, c, rs["state"][r], cs["state"][c])
                for r, c in self.fields.items()
            )
            rows.extend(
                ("contribution", r, c, rs["contribution"][r], cs["contribution"][c])
                for r, c in self.ledger.items()
            )
            for kind, rf, cf, expect, actual in rows:
                w = self.difference(kind, rf, cf, ac, expect, actual, cm, rm)
                if w and not self.record_downstream(w, cstate, rstate, cm, rm):
                    out.append(w)
        return out
