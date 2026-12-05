"""Link freshly graded development failures to independent diagnostic certificates."""

import argparse
import json
import sys
from collections import Counter, deque
from pathlib import Path

import yaml
from compare_ab_baseline import read

CERTIFICATES = Path("docs/optimization/evidence/misses.jsonl")
PRIMARY = {
    "historical_family_gap": "invariant_or_contract",
    "target_requires_denial": "semantic_observation",
    "external_intent": "external_intent",
    "identical_input_opposite_label": "external_intent",
    "no_intersecting_obligation": "invariant_or_contract",
    "no_match_in_closure": "joint_obligation_target_or_attribution",
    "no_violated_obligation_in_candidate_closure": "invariant_or_contract",
}


def check_miss(trial, mode, historical):
    from eligibility import certificate
    from historical_paths_audit import measure
    from opportunities import Machine, audit, possible_b
    from oracle import Reference, expression

    if trial.truth != historical["truth"]:
        raise ValueError(f"Changed development label for {trial.key}")
    if mode == "v1":
        result = measure(trial.baseline)
    elif mode == "rules":
        result = certificate(trial)
    elif "graph" not in historical.get("followup", {}):
        result = audit(trial, mode)
    else:
        result = None
    if result is not None and result != historical["diag"]:
        raise ValueError(
            f"Independent certificate differs for {trial.key}/{mode}: {result}"
        )
    closure = historical.get("followup", {})
    if "graph" in closure:
        model = Reference(yaml.safe_load(trial.candidate))
        machine = Machine(trial.candidate, list(model.grounded()), trial.truth[0])
        pending, seen = deque([(0, 0)]), {0}
        edges = deepest = 0
        while pending:
            node, depth = pending.popleft()
            deepest = max(deepest, depth)
            for choice, (child, allowed) in enumerate(machine.edges(node)):
                edges += 1
                if mode == "intent":
                    assert not possible_b(
                        trial, machine, node, child, choice, allowed, trial.properties
                    )
                else:
                    assert all(
                        expression(p, state)
                        for state in machine.positions[child].values()
                        for p in model.model["invariants"]
                    )
                if allowed and child not in seen:
                    seen.add(child)
                    pending.append((child, depth + 1))
        result = {
            "nodes": len(seen),
            "edges": edges,
            "max_depth": deepest,
            "violated_step_count": 0,
        }
        assert all(closure[k] == v for k, v in result.items())
    return result


def analyze(capture):
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root / "benchmarks/v2"), str(root / "benchmarks")]
    from panels import panel_trials

    trials = {t.key: t for name in ("legacy", "new") for t in panel_trials(name, "dev")}
    with CERTIFICATES.open() as stream:
        certificates = {
            (r["panel"], r["id"], r["mode"]): r
            for line in stream
            if (r := json.loads(line))["split"] == "dev"
            and r["mode"] in {"rules", "intent", "v1"}
        }
    misses, claim_failures, cause_failures = [], [], []
    counts, diagnostic_counts = Counter(), Counter()
    for panel in ("v1", "crosswalk", "v2"):
        legacy = panel == "v1"
        folder = capture / f"{panel}-dev"
        rows = read(folder / ("cases.json" if legacy else "rows.json.gz"))
        for row in rows:
            assert row["split"] == "dev"
            mode = row.get("mode", "v1")
            assert mode in {"rules", "intent", "v1"}
            trial = {"panel": panel, "id": row["id"], "mode": mode, "game": row["game"]}
            for idx, claim in enumerate(row["claims"]):
                if not claim["matched"]:
                    claim_failures.append(
                        dict(trial, claim_index=idx, replayed=claim["replayed"])
                    )
            if row["detected"] and not row.get("cause", row.get("identified")):
                cause_failures.append(trial)
            if row["detected"] or not row.get("positive", row.get("role") == "mutant"):
                continue
            cert = certificates.get((panel, row["id"], mode), {})
            reason = cert.get("diagnosis", "unclassified")
            primary = PRIMARY.get(reason, "unclassified")
            misses.append(
                dict(
                    trial,
                    primary=primary,
                    diagnosis=reason,
                    current_stop=row.get("reason", row["status"]),
                    independent_recheck=check_miss(trials[row["id"]], mode, cert)
                    if cert
                    else None,
                    historical_oracle_word=cert.get("truth_witness"),
                    historical_target_depth=cert.get("target_depth"),
                )
            )
            counts[primary] += 1
            diagnostic_counts[(mode, reason)] += 1
    return {
        "scope": "Fresh dev grades only. Prior independent oracle certificates are joined by panel, trial and mode after collection.",
        "misses": misses,
        "primary_counts": counts,
        "diagnosis_counts": {
            f"{m}/{r}": n for (m, r), n in sorted(diagnostic_counts.items())
        },
        "unmatched_claims": claim_failures,
        "inexact_causes_on_detections": cause_failures,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.capture), ensure_ascii=False, indent=2))
