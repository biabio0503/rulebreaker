"""Join independently graded rows to pre-run duty certificates for auditable miss attribution."""

import json
from collections import Counter

from tables import load


def main():
    cases = {c["id"]: c for c in load("oracle/cases.json")}
    cert = {
        c["id"]: c for c in load("oracle/split-audit.json")["positive_certificates"]
    }
    grades = load("grades/first.json.gz")
    rows = []
    for g in grades:
        ident, mode = g["id"], g["mode"]
        c = cases[ident]
        observed = (
            cert[ident]["named_duty_proves_registered_word"][mode]
            if c["positive"]
            else []
        )
        missed = c["positive"] and not g["detected"]
        wrong = [w for w in g["claims"] if not w["matched"]]
        cause_miss = g["detected"] and not g["cause"]
        risk_fp = [r for r in g["risks"] if not r["matched"]]
        if missed:
            if g["search_extent"] != "exhaustive":
                reason = "incomplete_search"
            elif not observed:
                reason = "no_preregistered_observing_duty"
            elif any(
                w["property"] in observed and not w["replayed"] for w in g["claims"]
            ):
                reason = "submitted_evidence_failed_replay"
            else:
                reason = "covered_target_without_matched_confirmation"
        else:
            reason = None
        rows.append(
            {
                "id": ident,
                "mode": mode,
                "family": c["family"],
                "domain": c["domain"],
                "label": c["label"],
                "positive": c["positive"],
                "detected": g["detected"],
                "E0_miss": reason,
                "certified_duty_ids_at_registered_witness": observed,
                "wrong_confirmations": [
                    {
                        "kind": w["kind"],
                        "id": w["property"],
                        "replayed": w["replayed"],
                        "word": w["actions"],
                    }
                    for w in wrong
                ],
                "cause_miss_after_detection": cause_miss,
                "registered_cause": c["causes"],
                "reported_matching_claim_causes": [
                    w["causes"] for w in g["claims"] if w["matched"]
                ],
                "unmatched_potential": [
                    {"kind": w["kind"], "id": w["property"], "replayed": w["replayed"]}
                    for w in risk_fp
                ],
                "compound": len(c["causes"]) > 1,
                "search_extent": g["search_extent"],
            }
        )
    summary = {}
    for mode in ("A", "B"):
        sub = [r for r in rows if r["mode"] == mode]
        summary[mode] = {
            "misses": dict(Counter(r["E0_miss"] for r in sub if r["E0_miss"])),
            "cases_with_wrong_confirmations": sum(
                bool(r["wrong_confirmations"]) for r in sub
            ),
            "cases_with_cause_miss_after_detection": sum(
                r["cause_miss_after_detection"] for r in sub
            ),
            "cases_with_unmatched_potential": sum(
                bool(r["unmatched_potential"]) for r in sub
            ),
            "normal_with_unmatched_potential": sum(
                bool(r["unmatched_potential"]) and not r["positive"] for r in sub
            ),
        }
    print(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
