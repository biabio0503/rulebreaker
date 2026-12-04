"""Collect and grade the supplementary fixed follow-up against its original four arms."""

import argparse
import gzip
import json
import tarfile
from pathlib import Path

from trial import (
    HERE,
    MANIFEST,
    aggregate,
    collect,
    compress,
    grade,
    inputs,
    key,
    manifest,
    panel,
    sha,
    write,
)

REVISION = "360a671"
COMMIT = "360a6717d1e75c5e14a99c60ded63092579df4c6"


def compare(folder, cases, source_hash):
    cert = json.loads((folder / "freeze.json").read_text())
    packed = (folder / "raw.json.gz").read_bytes()
    assert cert["commit"] == COMMIT and cert["input_sha256"] == source_hash
    assert cert["manifest_sha256"] == sha(MANIFEST.read_bytes())
    assert cert["raw_sha256"] == sha(packed)
    captures = json.loads(gzip.decompress(packed))
    raw = captures["predictions"]
    assert set(inputs(cases)) == set(raw)
    rows = {}
    for i, case in cases.items():
        row = grade(case, raw[i], raw[i + "/repair"])
        row["compiler_result"] = captures["compile"][i]
        row["compiled"] = row["compiler_result"] == "compiled"
        rows[i] = row
    previous = json.loads((HERE / "results/aggregates.json").read_text())
    common = set(rows)
    with tarfile.open(HERE / "results/captures.tar.gz") as archive:
        for product in previous:
            archived = archive.extractfile(product + "/raw.json.gz")
            compiler = json.loads(gzip.decompress(archived.read()))["compile"]
            common &= {i for i in compiler if compiler[i] == "compiled"}
    common &= {i for i in rows if rows[i]["compiled"]}
    report = {
        "all": aggregate(rows.values()),
        "common_compiler_support": aggregate([rows[i] for i in sorted(common)]),
    }
    for field in ("game", "feature"):
        tags = sorted({r[field] for r in rows.values()})
        report[field] = {
            tag: aggregate([r for r in rows.values() if r[field] == tag])
            for tag in tags
        }
    base = previous["5e3ee52"]
    delta = {}
    for name in ("all", "common_compiler_support"):
        delta[name] = {
            k: [v, report[name][k]]
            for k, v in base[name].items()
            if v != report[name][k]
        }
    (folder / "rows.json.gz").write_bytes(compress(rows))
    write(
        folder / "comparison.json",
        {
            "revision": COMMIT,
            "input_sha256": source_hash,
            "compared_with": "5e3ee52",
            "aggregate": report,
            "changes": delta,
        },
    )
    print(key({"all": report["all"], "changes": delta}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("collect", "grade"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cases, calibration = panel()
    receipt = json.loads(MANIFEST.read_text())
    assert receipt == manifest(cases, calibration)
    data = inputs(cases)
    assert receipt["input_sha256"] == sha(key(data).encode())
    if args.stage == "collect":
        collect(args.out, REVISION, data, 3, COMMIT)
    else:
        compare(args.out, cases, receipt["input_sha256"])


if __name__ == "__main__":
    main()
