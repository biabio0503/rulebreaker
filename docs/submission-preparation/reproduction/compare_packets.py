"""Compare frozen inference packets, E2 packets and event grades from a fresh capture."""

import argparse
import gzip
import hashlib
import json
import tarfile
from pathlib import Path

COST_FIELDS = frozenset(
    [
        "elapsed_ms",
        "rss_bytes",
        "peak_rss_bytes",
        "wall_ms",
        "process_wall_ms",
        "worker_wall_ms",
        "peak_rss_growth_bytes",
        "rss_mib",
        "worker_ms",
        "analysis_ms",
        "product_milliseconds",
        "initialize_compile_milliseconds",
        "import_compile_and_product_milliseconds",
        "sampled_rss_bytes",
        "wall_milliseconds",
    ]
)


def read(raw, name):
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)


def semantic(value):
    if isinstance(value, list):
        return [semantic(v) for v in value]
    if isinstance(value, dict):
        return {k: semantic(v) for k, v in value.items() if k not in COST_FIELDS}
    return value


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()


def indexed(rows):
    if isinstance(rows, dict):
        return rows
    keys = (
        "id",
        "case_id",
        "case",
        "arm",
        "mode",
        "ref",
        "version",
        "label",
        "split",
        "model",
    )

    def identity(i, r):
        if isinstance(r, dict):
            ids = tuple(str(r[k]) for k in keys if k in r)
            if ids:
                return "/".join(ids)
        return str(i)

    result = {identity(i, r): r for i, r in enumerate(rows)}
    if len(result) != len(rows):
        raise ValueError("Ambiguous row keys")
    return result


def compare(old, new):
    a, b = [semantic(indexed(v)) for v in (old, new)]
    if a.keys() != b.keys():
        raise ValueError("Different cohort")
    different = {
        k: {"old": digest(a[k]), "new": digest(b[k])} for k in a if a[k] != b[k]
    }
    return {
        "rows": len(a),
        "matching": len(a) - len(different),
        "different": different,
        "baseline_semantic_sha256": digest(a),
        "fresh_semantic_sha256": digest(b),
    }


def panels(path, data):
    if path.endswith("/grades.json.gz") and isinstance(data, dict):
        return data["rows"]
    if path.startswith("symmetry-"):
        return data["rows"]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("fresh", type=Path)
    parser.add_argument("suite", choices=["e1", "e2", "event"])
    args = parser.parse_args()
    base, out = args.source, args.fresh
    result = {}
    if args.suite == "e1":
        for f in sorted(base.rglob("*.gz")):
            name = str(f.relative_to(base))
            result[name] = compare(
                *[
                    panels(name, read((d / name).read_bytes(), name))
                    for d in (base, out)
                ]
            )
    elif args.suite == "e2":
        with tarfile.open(base / "raw.tar.gz") as archive:
            for member in archive:
                if member.isfile() and member.name.endswith((".gz", "scored.json")):
                    source = archive.extractfile(member)
                    assert source is not None
                    result[member.name] = compare(
                        read(source.read(), member.name),
                        read((out / member.name).read_bytes(), member.name),
                    )
    else:
        result["grades"] = compare(*[read(d.read_bytes(), d.name) for d in (base, out)])
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(any(v["different"] for v in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
