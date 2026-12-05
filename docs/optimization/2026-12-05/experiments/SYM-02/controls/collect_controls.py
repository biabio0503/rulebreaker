"""Collect a split into new immutable, hashed raw output before scoring."""

import argparse
import gzip
import json
import os
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from cohort import catalog, digest

ROOT = Path(__file__).resolve().parent


def verify_protocol():
    for line in (ROOT/"manifest.sha256").read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        if sha256((ROOT/name).read_bytes()).hexdigest() != expected:
            raise ValueError("Protocol manifest mismatch")


def collect(args):
    verify_protocol()
    rows = catalog(args.split)
    if digest(rows) != json.loads((ROOT/"freeze.json").read_text())[args.split]["catalog_sha256"]:
        raise ValueError("Catalog mismatch")
    if args.output.exists():
        raise FileExistsError(args.output)
    rows_out = []
    start = perf_counter()
    with tempfile.TemporaryDirectory() as cwd:
        for i, row in enumerate(rows):
            t0=perf_counter()
            try:
                completed=subprocess.run([args.python,"-IB",str(ROOT/"control_worker.py"),
                    str(args.backend.resolve()),args.strategy],input=json.dumps(row["candidate"]),
                    text=True,cwd=cwd,env={"PATH":os.defpath,"LC_ALL":"en_US.UTF-8","TZ":"UTC"},
                    capture_output=True,timeout=18,check=True)
                prediction=json.loads(completed.stdout)
                if prediction["rss_mib"] > 512:
                    prediction={"error":"rss_limit","rss_mib":prediction["rss_mib"]}
            except (subprocess.TimeoutExpired,subprocess.CalledProcessError,ValueError) as exc:
                prediction={"error":str(exc),"stderr":getattr(exc,"stderr",None)}
            rows_out.append({"row":i,"input_sha256":digest(row["candidate"]),
                             "elapsed_ms":round((perf_counter()-t0)*1000,3),**prediction})
    result={"split":args.split,"strategy":args.strategy,"revision":args.revision,
            "catalog_sha256":digest(rows),"worker_sha256":sha256((ROOT/"control_worker.py").read_bytes()).hexdigest(),
            "elapsed_ms":round((perf_counter()-start)*1000,3),"rows":rows_out}
    wire=gzip.compress(json.dumps(result,sort_keys=True,separators=(",",":")).encode(),mtime=0)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("xb") as target:
        target.write(wire)
    print(sha256(wire).hexdigest()," ",args.output.name,sep="")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--split",choices=("dev","test"),required=True)
    ap.add_argument("--strategy",choices=("off","prefix","ast","dependency"),required=True)
    ap.add_argument("--backend",type=Path,required=True)
    ap.add_argument("--python",required=True)
    ap.add_argument("--revision",required=True)
    ap.add_argument("--output",type=Path,required=True)
    collect(ap.parse_args())
