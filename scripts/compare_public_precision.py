"""Compare frozen public witnesses and count verified target matches."""

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def capture(folder):
    freeze = json.loads((folder / "freeze.json").read_bytes())
    raw = (folder / "raw.json.gz").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == freeze["raw_sha256"]
    return freeze, json.loads(gzip.decompress(raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT / "benchmarks/v2"), str(ROOT / "benchmarks")]
    from evaluation_common import key

    results = {}
    for split in ("dev", "validation"):
        for name in ("crosswalk", "v2"):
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
            results[folder] = modes
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
