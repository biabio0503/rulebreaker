"""Make/check scoped SHA-256 manifests without reading the sealed board-game cohort."""

import argparse
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PREFIXES = ["author", "inputs", "oracle", "runner", "scoring", "analysis"]
PINNED = [
    "EVENT_BENCHMARK_SPEC.md",
    "EVENT_DATASET.md",
    "MODELING_SCOPE.md",
    "grades/preflight.json",
    "oracle/split-audit.json",
]
MANIFEST = {"input": "INPUTS.sha256", "result": "RESULTS.sha256"}


def eligible(p):
    return (
        p.is_file()
        and "__pycache__" not in p.parts
        and not any(s.startswith(".") for s in p.relative_to(BASE).parts)
    )


def receipt(stage):
    if stage == "input":
        files = {p for d in PREFIXES for p in (BASE / d).rglob("*") if eligible(p)}
        files.update(BASE / n for n in PINNED)
        assert (
            len(list((BASE / "inputs/models").glob("*.json")))
            == len(list((BASE / "inputs/contracts").glob("*.json")))
            == 75
        )
        assert (BASE / "oracle/cases.json") in files
    else:
        files = {
            p for p in BASE.rglob("*") if eligible(p) and p.name != MANIFEST["result"]
        }
    return "".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(BASE)}\n"
        for p in sorted(files)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=list(MANIFEST))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    dest = BASE / MANIFEST[args.stage]
    body = receipt(args.stage)
    if args.check:
        if body != dest.read_text():
            raise SystemExit(f"{dest.name} mismatch")
    else:
        with dest.open("x") as f:
            f.write(body)
    print(dest.name, len(body.splitlines()), "files", sha256(body.encode()).hexdigest())


if __name__ == "__main__":
    main()
