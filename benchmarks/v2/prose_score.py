"""Finite behavior and grounding checks for separately authored Korean/English prose."""

import yaml
from oracle import Reference, expression


def grounded(field, aliases, draft, sentence):
    if any(alias.casefold() in field.casefold() for alias in aliases):
        return True
    # A generated opaque identifier is admissible with an explicit source mapping.
    return any(
        field in str(m.get("field", ""))
        and any(
            a.casefold() in sentence[m["start"] : m["end"]].casefold() for a in aliases
        )
        for m in draft.get("mapping", [])
    )


def equivalent(draft, spec, sentence):
    try:
        candidate = yaml.safe_load(draft["source"])
        oracle = Reference(candidate)
        if len(candidate["actors"]) != 1:
            return False
        moves = list(oracle.grounded())
        # Require a single legal choice at each live position, and none once ended.
        for f, domain in candidate["state"].items():
            if (
                not grounded(f, spec["field"], draft, sentence)
                or domain["initial"] != spec["initial"]
            ):
                continue
            position = oracle.initial
            actor = oracle.default
            visited = set()
            for _ in range(len(spec["edges"]) + 1):
                row = position[actor]
                observed = row[f]
                if observed in visited:
                    break
                visited.add(observed)
                successors = [
                    (m, after)
                    for m in moves
                    for after, ok in [oracle.step(position, m)]
                    if ok
                ]
                terminal = bool(expression(candidate.get("terminal", False), row))
                if observed in spec["terminal"]:
                    if (
                        terminal
                        and not successors
                        and len(visited) == len(spec["edges"]) + 1
                    ):
                        return True
                    break
                if (
                    terminal
                    or len(successors) != 1
                    or str(observed) not in spec["edges"]
                ):
                    break
                m, position = successors[0]
                if not grounded(m["action"], spec["action"], draft, sentence):
                    break
                if position[actor][f] != spec["edges"][str(observed)]:
                    break
    except (KeyError, TypeError, ValueError, IndexError):
        return False
    return False


def grade_prose(specs, raw):
    rows = []
    for k, s in specs.items():
        first = raw[k + "/base"]
        if s["panel"] == "clarification":
            concrete = any(
                a.casefold() in q.casefold()
                for q in first.get("questions", [])
                for a in s["question_about"]
            )
            full = s["base"] + " " + s["answer"]
            follow = raw[k + "/clarified"].get("candidates", [])
            ok = (
                concrete
                and not first.get("candidates")
                and len(follow) == 1
                and equivalent(follow[0], specs[s["expected"]], full)
            )
            rows.append(
                {
                    "id": k,
                    "language": s["language"],
                    "panel": s["panel"],
                    "concrete_question": concrete,
                    "success": ok,
                }
            )
        else:
            grades = {}
            for form in ("base", "paraphrase"):
                output = raw[k + "/" + form]
                drafts = output.get("candidates", [])
                grades[form] = len(drafts) == 1 and equivalent(drafts[0], s, s[form])
                grades[form + "_abstained"] = not bool(drafts)
            rows.append(
                {"id": k, "language": s["language"], "panel": s["panel"], **grades}
            )
    return rows
