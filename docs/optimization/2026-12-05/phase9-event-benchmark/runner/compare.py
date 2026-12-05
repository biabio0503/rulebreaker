"""Verify both capture receipts; compare complete semantic output excluding measured costs."""

import argparse
import gzip
import json
from pathlib import Path

from collect import canonical, sha, write


def load(folder):
    frozen = json.loads((folder / "freeze.json").read_text())
    raw = (folder / "predictions.json.gz").read_bytes()
    if sha(raw) != frozen["predictions_sha256"]:
        raise ValueError("Prediction bytes differ from the freeze receipt")
    if sha((folder / "environment.json").read_bytes()) != frozen["environment_sha256"]:
        raise ValueError("Environment bytes differ from the freeze receipt")
    rows = json.loads(gzip.decompress(raw))
    if {k: r["input_sha256"] for k, r in rows.items()} != frozen["input_sha256"]:
        raise ValueError("Mode inputs differ from the freeze receipt")
    return rows


def semantics(packet):
    return {k: v for k, v in packet.items() if k not in {"rss_bytes", "elapsed_ms"}}


def changes(a, b, prefix=""):
    if a == b:
        return []
    if isinstance(a, dict) and isinstance(b, dict):
        found = []
        for key in sorted(a.keys() | b.keys()):
            path = prefix + "/" + str(key)
            if key not in a or key not in b:
                found.append(path)
            else:
                found.extend(changes(a[key], b[key], path))
        return found
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [
            p
            for i, (u, v) in enumerate(zip(a, b))
            for p in changes(u, v, prefix + "/" + str(i))
        ]
    return [prefix]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("repeat", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("Choose a fresh comparison file")
    first, repeat = map(load, (args.first, args.repeat))
    if set(first) != set(repeat) or any(
        first[k]["input_sha256"] != repeat[k]["input_sha256"] for k in first
    ):
        raise ValueError("Captures used different inputs")
    comparison = {}
    for op in ("e0", "e1", "cause"):
        ids = []
        hashes = {}
        field_counts = {}
        for ident in first:
            a, b = map(semantics, (first[ident][op], repeat[ident][op]))
            hashes[ident] = [sha(canonical(a)), sha(canonical(b))]
            if a != b:
                ids.append(ident)
                field_counts[ident] = changes(a, b)
        comparison[op] = {
            "matching": len(first) - len(ids),
            "total": len(first),
            "mismatches": ids,
            "changed_field_paths": field_counts,
            "semantic_hashes": hashes,
        }
    write(args.out, comparison)


if __name__ == "__main__":
    main()
