"""Run a fixed product backend on anonymous prose and freeze outputs before offline scoring."""

import argparse
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent.parent
ROOT = BENCH.parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", required=True)
    p.add_argument("--inputs", required=True, type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--only-new",
        action="store_true",
        help="Skip the historical eight, e.g. for the documented positive control.",
    )
    a = p.parse_args()
    revision = (
        subprocess.check_output(
            ["git", "rev-parse", "--verify", a.revision + "^{commit}"], cwd=ROOT
        )
        .decode()
        .strip()
    )
    cases = json.loads(a.inputs.read_bytes())
    original = json.loads(
        (BENCH / "reports/independent-prose-inputs.json").read_bytes()
    )
    if a.only_new:
        original = []
    all_texts = [("new/" + x["case"], x["text"]) for x in cases] + [
        ("historical/" + x["id"], x["text"]) for x in original
    ]
    raw = {}
    with tempfile.TemporaryDirectory(prefix="rulebreak-draft-worker-") as temp:
        scratch = Path(temp)
        backend = scratch / "backend"
        workdir = scratch / "empty"
        workdir.mkdir()
        code = hashlib.sha256()
        packed = subprocess.check_output(
            ["git", "archive", revision, "backend"], cwd=ROOT
        )
        with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
            for member in archive.getmembers():
                if (
                    not member.isfile()
                    or not member.name.startswith("backend/")
                    or ".." in Path(member.name).parts
                ):
                    continue
                dst = scratch / member.name
                dst.parent.mkdir(exist_ok=True, parents=True)
                dst.write_bytes(archive.extractfile(member).read())
        for f in sorted(backend.rglob("*.py")):
            code.update(str(f.relative_to(backend)).encode() + b"\0" + f.read_bytes())
        for opaque, text in all_texts:
            try:
                p = subprocess.run(
                    [sys.executable, "-I", "-B", str(HERE / "worker.py"), str(backend)],
                    cwd=workdir,
                    env={"PATH": os.defpath, "LANG": "C"},
                    input=text,
                    text=True,
                    capture_output=True,
                    check=False,
                    timeout=18,
                )
                raw[opaque] = (
                    json.loads(p.stdout)
                    if p.returncode == 0
                    else {"error": "worker_failure", "detail": p.stderr[-1300:]}
                )
            except subprocess.TimeoutExpired:
                raw[opaque] = {"error": "timeout"}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "revision": revision,
        "backend_sha256": code.hexdigest(),
        "worker_sha256": hashlib.sha256((HERE / "worker.py").read_bytes()).hexdigest(),
        "new_inputs_sha256": hashlib.sha256(a.inputs.read_bytes()).hexdigest(),
        "outputs": raw,
    }
    a.out.write_bytes(
        gzip.compress(
            json.dumps(
                result, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            ).encode(),
            mtime=0,
        )
    )
    print(
        revision,
        len(raw),
        sum(row.get("http") == 200 for row in raw.values()),
        hashlib.sha256(a.out.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    main()
