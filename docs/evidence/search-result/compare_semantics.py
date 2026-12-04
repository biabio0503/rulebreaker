"""Compare all public predictions and scored rows, excluding only wall-clock and RSS."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def load(folder, name):
    p = folder / name
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def canonical(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def semantic(row):
    return {
        k: v
        for k, v in row.items()
        if k not in {"elapsed_ms", "rss_bytes", "peak_rss_bytes"}
    }


def rows(folder, name):
    data = load(folder, name)
    if isinstance(data, list):
        data = {(r["id"], r.get("mode", "")): r for r in data}
    return {k: semantic(v) for k, v in data.items()}


def compare(before, after):
    totals = {}
    for split in ("dev", "validation"):
        for panel in ("crosswalk", "v2", "v1"):
            name = f"{panel}-{split}"
            a, b = before / name, after / name
            if panel == "v1":
                meta = [load(f, "summary.json") for f in (a, b)]
                assert all(
                    canonical(meta[0][k]) == canonical(meta[1][k])
                    for k in ("limits", "corpus_sha256")
                )
                files = ["evidence.json.gz", "cases.json"]
            else:
                meta = [load(f, "freeze.json") for f in (a, b)]
                for f, m in zip((a, b), meta, strict=True):
                    assert (
                        hashlib.sha256((f / "raw.json.gz").read_bytes()).hexdigest()
                        == m["raw_sha256"]
                    )
                assert all(
                    meta[0][k] == meta[1][k]
                    for k in (
                        "count",
                        "input_sha256",
                        "contract_sha256",
                        "eligibility_sha256",
                        "worker_sha256",
                    )
                )
                files = ["raw.json.gz", "rows.json.gz"]
            counts = Counter()
            for idx, f in enumerate(files):
                left, right = rows(a, f), rows(b, f)
                assert left.keys() == right.keys(), (f, name)
                for key, old in left.items():
                    new = right[key]
                    assert canonical(old) == canonical(new), (
                        name,
                        key,
                        [k for k in old if canonical(old[k]) != canonical(new.get(k))],
                    )
                    if idx == 0:
                        counts["identical_predictions"] += 1
                        counts["identical_witnesses"] += len(
                            new.get("findings", new.get("reports", []))
                        )
                    else:
                        counts["identical_graded_rows"] += 1
                        counts["target_matches"] += new["detected"]
                        counts["exact_registered_cause"] += new.get(
                            "cause", new.get("identified", False)
                        )
            totals[name] = counts
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.before, args.after), indent=2))
