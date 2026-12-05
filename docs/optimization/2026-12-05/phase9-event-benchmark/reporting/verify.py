"""Rebuild independent artifacts in a temporary directory and compare published bytes."""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    checks = []

    def run(name, argv, *, capture=False):
        proc = subprocess.run(argv, cwd=BASE, check=True, capture_output=True)
        checks.append(name)
        return proc.stdout if capture else None

    def match(name, expected, actual):
        if expected != actual:
            raise AssertionError(name)
        checks.append(name)

    py = [sys.executable, "-B"]
    with tempfile.TemporaryDirectory(prefix="rb-event-audit-") as temp:
        tmp = Path(temp)
        run("input receipt", [*py, "analysis/seal.py", "input", "--check"])
        run(
            "rebuild authored dataset",
            [*py, "author/build.py", "--out", str(tmp / "data")],
        )
        built = sorted((tmp / "data").rglob("*.json"))
        assert len(built) == 154
        for f in built:
            if f.read_bytes() != (BASE / f.relative_to(tmp / "data")).read_bytes():
                raise AssertionError(str(f))
        checks.append("154 authored artifacts byte-identical")
        run(
            "75 compiler revision fingerprints",
            [*py, "runner/fingerprint.py", "--check"],
        )
        run(
            "75 independent oracle preflights",
            [*py, "scoring/preflight.py", "--out", str(tmp / "pre.json")],
        )
        match(
            "preflight receipt",
            (tmp / "pre.json").read_bytes(),
            (BASE / "grades/preflight.json").read_bytes(),
        )
        match(
            "split certificates",
            (BASE / "oracle/split-audit.json").read_bytes(),
            run("split audit", [*py, "analysis/certify.py"], capture=True),
        )
        run(
            "historical independent-evidence regression",
            [*py, "scoring/test_evidence.py"],
        )
        run("official vs binary metric regression", [*py, "analysis/test_metrics.py"])
        run(
            "compare captures",
            [
                *py,
                "runner/compare.py",
                "raw/first",
                "raw/repeat",
                "--out",
                str(tmp / "compare.json"),
            ],
        )
        match(
            "raw repeat receipt",
            (tmp / "compare.json").read_bytes(),
            (BASE / "raw/repeat-comparison.json").read_bytes(),
        )
        for name in ("first", "repeat"):
            path = tmp / (name + ".json.gz")
            run(
                "independent regrade " + name,
                [*py, "scoring/grade.py", "raw/" + name, str(path)],
            )
            match(
                "grade bytes " + name,
                path.read_bytes(),
                (BASE / "grades" / path.name).read_bytes(),
            )
        match(
            "published metrics",
            (BASE / "metrics.json").read_bytes(),
            run("recompute all metrics", [*py, "analysis/metrics.py"], capture=True),
        )
        match(
            "diagnostic evidence",
            (BASE / "grades/diagnostics.json").read_bytes(),
            run(
                "recompute diagnostics", [*py, "reporting/diagnostics.py"], capture=True
            ),
        )
        for group, name in (
            ("report", "EVENT_BENCHMARK_REPORT.md"),
            ("comparison", "DOMAIN_COMPARISON.md"),
        ):
            table = run(
                "regenerate tables " + group,
                [*py, "reporting/tables.py", group],
                capture=True,
            ).strip()
            assert table in (BASE / name).read_bytes()
        links = 0
        for doc in BASE.glob("*.md"):
            for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text()):
                if not link.startswith(("https://", "http://")):
                    assert (doc.parent / link).exists(), (doc, link)
                    links += 1
        checks.append(f"{links} local report links")
    product_paths = [
        "backend",
        "frontend",
        "benchmarks",
        "tests",
        "README.md",
        "uv.lock",
    ]
    for commit in ["4dd5ba2", "fb922c7"]:
        run(
            "product and readme exact tree vs " + commit,
            [
                "git",
                "-C",
                str(ROOT),
                "diff",
                "--exit-code",
                commit,
                "--",
                *product_paths,
            ],
        )
    capture_env = (BASE / "raw/first/environment.json").read_bytes()
    match(
        "environment is first capture",
        (BASE / "environment.json").read_bytes(),
        capture_env,
    )
    report = {
        "passed": checks,
        "count": len(checks),
        "input_receipt_sha256": sha256(
            (BASE / "INPUTS.sha256").read_bytes()
        ).hexdigest(),
        "raw_commit": "5e93dc1",
        "frozen_input_commit": "a126ac2",
        "product": "4dd5ba2",
    }
    data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(data)
    print(data)


if __name__ == "__main__":
    main()
