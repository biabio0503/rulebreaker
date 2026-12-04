"""Compare frozen public witnesses and independently check edition input substitutions."""

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def capture(folder):
    freeze = json.loads((folder / "freeze.json").read_bytes())
    raw = (folder / "raw.json.gz").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == freeze["raw_sha256"]
    return freeze, json.loads(gzip.decompress(raw))


def check_context(payload, witness, context):
    from evidence import reason
    from oracle import Reference, expression
    from reference_score import key

    assert witness["certainty"] == "CONFIRMED" and witness["kind"] in {
        "permission",
        "terminal",
    }
    policy = payload["request"]["reference_policy"]
    assert witness["kind"] in policy["required"] or "*" in policy["required"]
    assert witness["kind"] not in policy.get("allowed", [])
    # These public captures use the same actor and field names in both editions.
    assert not payload["request"].get("alignment")
    c, r = (Reference(yaml.safe_load(payload[k])) for k in ("candidate", "reference"))
    word = witness["moves"]
    assert word == witness["reference_moves"]
    cp, _ = c.replay(word)
    rp, _ = r.replay(word)
    index = len(word) - (witness["kind"] == "permission")
    left, right = deepcopy(cp[index]), deepcopy(rp[index])
    for label, onset in context.items():
        field, _, seat = label.partition("[")
        field = field.split(".")[-1]
        actors = [seat.removesuffix("]")] if seat else list(left)
        if not seat:
            assert c.model["state"][field]["scope"] == "shared"
        for actor in actors:
            difference = [
                key(a[actor][field]) != key(b[actor][field])
                for a, b in zip(cp, rp, strict=True)
            ]
            assert 0 <= onset <= index and all(difference[onset : index + 1])
            assert not onset or not difference[onset - 1]
            left[actor][field], right[actor][field] = (
                right[actor][field],
                left[actor][field],
            )

    def decide(engine, position):
        if witness["kind"] == "permission":
            _, allowed = engine.step(position, word[-1])
            return reason(engine, position, word[-1], allowed)
        assert not engine.model.get("outcomes")
        return expression(
            engine.model.get("terminal", False), position[witness["actor"]]
        )

    before = (decide(c, cp[index]), decide(r, rp[index]))
    assert (
        before[0] != before[1] and (decide(c, left), decide(r, right)) == before[::-1]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
    import reference_run
    from panels import panel_trials
    from reference_score import key

    results = {}
    for split, count in (("dev", 90), ("validation", 30)):
        reference_run.SPLITS = {split: count}
        for name, panel in (("crosswalk", "legacy"), ("v2", "new")):
            folder = f"{name}-{split}"
            old_meta, old = capture(args.before / folder)
            new_meta, new = capture(args.after / folder)
            assert all(
                old_meta[k] == new_meta[k]
                for k in (
                    "input_sha256",
                    "contract_sha256",
                    "eligibility_sha256",
                    "worker_sha256",
                )
            )
            assert old.keys() == new.keys()
            trials = {t.key: t for t in panel_trials(panel) if t.split == split}
            with gzip.open(args.after / folder / "rows.json.gz") as stream:
                grades = {(r["id"], r["mode"]): r for r in json.load(stream)}
            modes = {}
            for ident, row in new.items():
                case, mode = ident.rsplit("/", 1)
                tally = modes.setdefault(mode, Counter())
                previous, current = old[ident]["findings"], row["findings"]
                prior, present = (
                    Counter(key(w) for w in ws) for ws in (previous, current)
                )
                tally.update(
                    predictions=1,
                    witnesses=len(previous),
                    lost=(prior - present).total(),
                    added=(present - prior).total(),
                )
                confirmed = [w for w in current if w["certainty"] == "CONFIRMED"]
                tuples = {
                    key([w["property_id"], w["locations"], w["moves"]])
                    for w in confirmed
                }
                tally["duplicate_confirmations"] += len(confirmed) - len(tuples)
                grade = grades[case, mode]
                unmatched = any(not c["matched"] for c in grade["claims"])
                tally["cases_with_unmatched"] += unmatched
                tally["detected_also_unmatched"] += grade["detected"] and unmatched
                contexts = row.get("reference_context", [])
                if contexts:
                    assert mode == "reference" and len(contexts) == len(current)
                    # The frozen grader emits the first occurrence of each tuple
                    # in submission order. Only transfer that grade after checking identity.
                    graded = iter(grade["claims"])
                    assert len(confirmed) == len(tuples)
                    for w, ctx in zip(current, contexts, strict=True):
                        if w["certainty"] != "CONFIRMED":
                            assert not ctx
                            continue
                        claim = next(graded)
                        assert (
                            claim["property"] == w["property_id"]
                            and claim["word"] == w["moves"]
                        )
                        if ctx:
                            check_context(trials[case].input(mode), w, ctx)
                            tally["verified_contexts"] += 1
                            tally["verified_input_onsets"] += len(ctx)
                            tally["context_with_unmatched_target"] += not claim[
                                "matched"
                            ]
                    assert next(graded, None) is None
            results[folder] = modes
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
