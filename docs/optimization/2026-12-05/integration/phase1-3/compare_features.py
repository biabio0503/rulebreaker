"""Compare outputs for every model against archived, independently accepted results."""

import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parents[1] / "experiments"
COST = {
    "elapsed_ms",
    "rss_bytes",
    "rss_mib",
    "worker_ms",
    "process_wall_ms",
    "peak_rss_bytes",
    "peak_rss_growth_bytes",
    "analysis_ms",
    "worker_wall_ms",
}


def read(p):
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == ".gz" else b)


def semantic(obj):
    if isinstance(obj, list):
        return [semantic(item) for item in obj]
    if isinstance(obj, dict):
        return {k: semantic(v) for k, v in obj.items() if k not in COST}
    return obj


def compare(label, old, new):
    assert old.keys() == new.keys()
    lost = [
        hashlib.sha256(key.encode()).hexdigest()[:16]
        for key in old
        if semantic(old[key]) != semantic(new[key])
    ]
    return {
        "cohort": label,
        "rows": len(old),
        "identical": len(old) - len(lost),
        "changed": lost,
    }


def index(rows, keys, fields):
    return {"|".join(str(r[k]) for k in keys): {f: r[f] for f in fields} for r in rows}


def main():
    out = []
    for split in ("dev", "validation"):
        files = [
            EXP / "SYM-02/e1" / ("candidate-" + split) / "raw.json.gz",
            HERE / ("e1-" + split) / "raw.json.gz",
        ]
        out.append(
            compare(
                "E1-" + split,
                *(index(read(f), ["case_id", "arm"], ["product"]) for f in files),
            )
        )
    for split in ("dev", "test"):
        for variant in ("off", "dependency"):
            files = [
                EXP / "SYM-02/controls/raw" / f"{split}-89bdb65-{variant}.json.gz",
                HERE / f"symmetry-{split}-{variant}.json.gz",
            ]
            out.append(
                compare(
                    f"symmetry-{split}-{variant}",
                    *(
                        index(
                            read(f)["rows"],
                            ["row"],
                            ["input_sha256", "families", "result"],
                        )
                        for f in files
                    ),
                )
            )
    files = [EXP / "COVERAGE-03/frozen-panel.json.gz", HERE / "coverage-frozen.json.gz"]
    out.append(
        compare(
            "frozen-coverage",
            *({k: v["contract_coverage"] for k, v in read(f).items()} for f in files),
        )
    )
    files = [EXP / "COVERAGE-03/panel-product.json.gz", HERE / "coverage.json.gz"]
    out.append(
        compare(
            "registered-coverage-development",
            *({k: v["contract_coverage"] for k, v in read(f).items()} for f in files),
        )
    )
    files = [
        HERE.parents[1] / "metrics/CAUSE-01/synthetic-final.json",
        HERE / "cause.json",
    ]
    out.append(
        compare(
            "A/B-source-interventions",
            *(
                index(
                    read(f)["runs"],
                    ["mode", "id"],
                    [
                        "product",
                        "independent_exact",
                        "independent_replay",
                        "strict_exact",
                        "minimal_status",
                    ],
                )
                for f in files
            ),
        )
    )
    (HERE / "feature-rows.json").write_text(json.dumps(out, indent=2) + "\n")
    assert all(not row["changed"] for row in out), out


if __name__ == "__main__":
    main()
