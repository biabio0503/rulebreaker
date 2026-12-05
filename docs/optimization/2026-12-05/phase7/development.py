"""Compare merge keys and prefix/word minimization after independent grading on development."""

import gzip
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


def key(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def main():
    aggregate = {}
    for panel in ("v1-dev", "crosswalk-dev", "v2-dev"):
        v1 = panel.startswith("v1")
        root = HERE / "e0" / panel
        tally = Counter()
        for packet in read(
            root / ("evidence.json.gz" if v1 else "raw.json.gz")
        ).values():
            warnings = packet["reports"] if v1 else packet["findings"]
            words = [key(w["moves"]) for w in warnings]
            full = [key(w) for w in warnings]
            simplified = [
                key(
                    (
                        w.get("property_id", w.get("rule")),
                        w.get("actor"),
                        w["kind"],
                        w.get("expected"),
                        w.get("actual"),
                        w.get("observed"),
                        w["moves"],
                        w.get("normal"),
                        w.get("causes"),
                    )
                )
                for w in warnings
            ]
            tally.update(
                warnings=len(warnings),
                exact_distinct=len(set(full)),
                grounded_word_distinct=len(set(words)),
                duty_evidence_distinct=len(set(simplified)),
            )
        aggregate[panel] = dict(tally)
    details = [
        json.loads(x)
        for x in gzip.decompress(
            (HERE / "explanations.jsonl.gz").read_bytes()
        ).splitlines()
    ]
    obs = [r for r in details if r["split"] == "dev" and "deletion" in r]
    misses = [r for r in obs if not r["attributed_targets"]]
    prefix = Counter(
        "endpoint_unlinked"
        if r["candidate_only_targets_at_endpoint"]
        else "earlier_only"
        if r["candidate_only_targets_on_any_prefix"]
        else "no_target"
        for r in misses
    )
    out = {
        "development_keys": aggregate,
        "unattributed_v2_prefixes": dict(prefix),
        "confirmed_v2": len(obs),
        "first_before_last": sum(r["first"] < r["endpoint"] for r in obs),
        "already_shortest_subsequence": sum(
            len(r["deletion"]["shortest_subsequence_indexes"]) == r["endpoint"]
            for r in obs
        ),
        "original_moves": sum(r["endpoint"] for r in obs),
        "shortest_subsequence_moves": sum(
            len(r["deletion"]["shortest_subsequence_indexes"]) for r in obs
        ),
        "subsequence_probes": sum(
            r["deletion"]["shorter_subsequence_probes"] for r in obs
        ),
    }
    (HERE / "development.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
