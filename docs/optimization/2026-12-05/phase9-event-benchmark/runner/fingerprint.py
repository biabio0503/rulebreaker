"""Bind source JSON to compiler revision IDs without invoking transition or verification code."""

import argparse
import json
import os
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


def compile_only(backend, fence):
    restrict = runpy.run_path(str(fence))["restrict_reads"]
    sys.path.insert(0, str(backend))
    restrict(backend)
    from rulebreak.dsl.compiler import compile_model

    hashes = [compile_model(text).digest for text in json.load(sys.stdin)]
    if any(k.startswith(("rulebreak.engine", "rulebreak.verify")) for k in sys.modules):
        raise RuntimeError("Unexpected execution or verification import in compiler")
    print(json.dumps(hashes))


def fingerprint(sources, stage):
    process = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(stage / "fingerprint.py"),
            "--compile-only",
            str(stage / "backend"),
            str(stage / "benchmarks/worker.py"),
        ],
        cwd=stage / "empty",
        env={"PATH": os.defpath, "LANG": "C"},
        check=True,
        input=json.dumps(sources).encode(),
        stdout=subprocess.PIPE,
    )
    return json.loads(process.stdout)


def main():
    from collect import BENCH, provision, write

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=BENCH / "inputs")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    paths = sorted((args.inputs / "models").glob("*.json"))
    if len(paths) != 75:
        raise ValueError("Expected all 75 source documents")
    with tempfile.TemporaryDirectory(prefix="rb9-compile-only-") as tmp:
        stage = Path(tmp).resolve()
        provision(stage)
        (stage / "fingerprint.py").write_bytes(Path(__file__).read_bytes())
        values = fingerprint([path.read_text() for path in paths], stage)
    hashes = {path.stem: v for path, v in zip(paths, values, strict=True)}
    file = args.inputs / "revisions.json"
    if args.check:
        if hashes != json.loads(file.read_text()):
            raise ValueError("Compiler hashes differ")
    else:
        if file.exists():
            raise FileExistsError(file)
        write(file, hashes)
    print(f"{len(hashes)} model revisions")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--compile-only":
        compile_only(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    else:
        main()
