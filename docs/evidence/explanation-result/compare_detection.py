"""Compare each public decision, graded target, and replay across frozen captures."""

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def read(path):
    content = path.read_bytes()
    if path.suffix == ".gz":
        content = gzip.decompress(content)
    return json.loads(content)


def same(left, right):
    # JSON booleans must not compare equal to the integers 0 and 1.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def select(row, fields):
    return {field: row[field] for field in fields}


def detection(witness):
    if witness is None:
        return None
    return select(
        witness,
        (
            "condition",
            "certainty",
            "kind",
            "property_id",
            "basis",
            "source",
            "actor",
            "moves",
            "reference_moves",
            "expected",
            "actual",
            "observed",
            "trace",
            "reference_trace",
            "initial",
            "reference_initial",
            "loop_start",
            "certificate",
        ),
    )


def compare_semantic(before, after):
    certificates = [read(folder / "freeze.json") for folder in (before, after)]
    for field in (
        "input_sha256",
        "worker_sha256",
        "contract_sha256",
        "eligibility_sha256",
    ):
        assert certificates[0][field] == certificates[1][field], field
    for folder, cert in zip((before, after), certificates, strict=True):
        assert (
            hashlib.sha256((folder / "raw.json.gz").read_bytes()).hexdigest()
            == cert["raw_sha256"]
        )
    prior, current = (read(folder / "raw.json.gz") for folder in (before, after))
    assert prior.keys() == current.keys()
    counts = {}
    for key, left in prior.items():
        right = current[key]
        total = counts.setdefault(left["mode"], Counter())
        fields = (
            "mode",
            "status",
            "search_extent",
            "reason",
            "bounds",
            "candidate_hash",
            "reference_hash",
            "states",
            "transitions",
            "coverage",
            "dependent_observations",
        )
        assert same(select(left, fields), select(right, fields)), key
        assert same(left.get("reference_context"), right.get("reference_context")), key
        assert same(detection(left["witness"]), detection(right["witness"])), key
        total["predictions"] += 1
        for old, new in zip(left["findings"], right["findings"], strict=True):
            assert same(detection(old), detection(new)), key
            total["witnesses"] += 1
            total["confirmed"] += old["certainty"] == "CONFIRMED"
            total["cause_location_lists_changed"] += not same(
                old["causes"], new["causes"]
            )
            total["related_location_lists_changed"] += not same(
                old["locations"], new["locations"]
            )
    left_rows, right_rows = (
        {(row["id"], row["mode"]): row for row in read(folder / "rows.json.gz")}
        for folder in (before, after)
    )
    assert left_rows.keys() == right_rows.keys()
    for key, old in left_rows.items():
        new = right_rows[key]
        fields = (
            "positive",
            "detected",
            "eligibility",
            "reason",
            "status",
            "states",
            "transitions",
        )
        assert same(select(old, fields), select(new, fields)), key
        total = counts[old["mode"]]
        total["target_cases_detected"] += old["detected"]
        total["exact_cause_lost"] += old["cause"] and not new["cause"]
        total["exact_cause_gained"] += new["cause"] and not old["cause"]
        for left, right in zip(old["claims"], new["claims"], strict=True):
            fields = ("matched", "oracle_supported", "property", "replayed", "word")
            assert same(select(left, fields), select(right, fields)), key
            total["graded_claims"] += 1
            total["claims_matching_targets"] += bool(left["matched"])
    return counts


def compare_historical(before, after):
    old_meta, new_meta = (read(folder / "summary.json") for folder in (before, after))
    for field in ("limits", "corpus_sha256"):
        assert same(old_meta[field], new_meta[field]), field
    prior, current = (read(folder / "evidence.json.gz") for folder in (before, after))
    assert prior.keys() == current.keys()
    counts = Counter()
    for key, old in prior.items():
        fields = ("cutoff", "digest", "engine_version", "reports", "status", "visited")
        assert same(select(old, fields), select(current[key], fields)), key
        counts["predictions"] += 1
        counts["witnesses"] += len(old["reports"])
    left_rows, right_rows = (
        {row["id"]: row for row in read(folder / "cases.json")}
        for folder in (before, after)
    )
    assert left_rows.keys() == right_rows.keys()
    for key, old in left_rows.items():
        fields = ("role", "detected", "identified", "status", "claims")
        assert same(select(old, fields), select(right_rows[key], fields)), key
        counts["target_cases_detected"] += old["detected"]
        counts["claims_matching_targets"] += sum(
            bool(claim["matched"]) for claim in old["claims"]
        )
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    totals = {}
    for split in ("dev", "validation"):
        for panel in ("v1", "crosswalk", "v2"):
            name = f"{panel}-{split}"
            compare = compare_historical if panel == "v1" else compare_semantic
            totals[name] = compare(args.before / name, args.after / name)
    print(json.dumps(totals, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
