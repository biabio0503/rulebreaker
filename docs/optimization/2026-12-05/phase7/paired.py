"""Cross over isolated candidate and base workers on every tenth sorted public development input."""

import gzip
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

from measure import BASE, HERE, ROOT, digest, stats


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    b1 = ROOT / "benchmarks"
    b2 = b1 / "v2"
    sys.path[:0] = [str(b2), str(b1)]
    from inputs import payloads

    v2 = module(b2 / "run.py", "paired_v2")
    # Load anonymous sources by the previously frozen development manifest (no labels).
    v1_keys = sorted(
        json.loads(gzip.decompress((HERE / "e0/v1-dev/evidence.json.gz").read_bytes()))
    )
    data = {
        "V1": [
            (k, (b1 / "mutations" / (k + ".yaml")).read_text()) for k in v1_keys[::10]
        ]
    }
    dev = payloads("legacy", False, "dev")
    for mode in ("rules", "intent"):
        data[mode] = [(k, dev[k]) for k in sorted(dev) if k.endswith("/" + mode)][::10]
    candidate = sys.argv[1]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        empty = folder / "empty"
        empty.mkdir()
        for arm, rev in (("base", BASE), ("candidate", candidate)):
            dst = folder / arm
            dst.mkdir()
            archive = subprocess.check_output(
                ["git", "archive", rev, "backend"], cwd=ROOT
            )
            subprocess.run(["tar", "xf", "-", "-C", dst], input=archive, check=True)
        for i in range(3):
            for mode, items in data.items():
                for j, (ident, payload) in enumerate(items):
                    pair = {}
                    for arm in (
                        ("candidate", "base") if (i + j) % 2 else ("base", "candidate")
                    ):
                        src = folder / arm / "backend"
                        if mode == "V1":
                            cmd = [
                                sys.executable,
                                "-I",
                                "-B",
                                str(b1 / "worker.py"),
                                str(src),
                            ]
                            result = json.loads(
                                subprocess.check_output(
                                    cmd,
                                    cwd=empty,
                                    input=payload,
                                    text=True,
                                    timeout=18,
                                    env={"PATH": os.defpath, "LANG": "C"},
                                )
                            )
                        else:
                            _, result = v2.worker((ident, payload, src, empty))
                        pair[arm] = {
                            "ms": result["elapsed_ms"],
                            "rss": result.get(
                                "rss_bytes", result.get("peak_rss_bytes")
                            ),
                            "receipt": digest(
                                {
                                    k: v
                                    for k, v in result.items()
                                    if k
                                    not in {"elapsed_ms", "rss_bytes", "peak_rss_bytes"}
                                }
                            ),
                        }
                    assert pair["base"]["receipt"] == pair["candidate"]["receipt"]
                    rows.append(
                        {"repeat": i, "case": digest(ident)[:16], "mode": mode, **pair}
                    )
    out = {}
    for group in ("all", *data):
        selected = [r for r in rows if group == "all" or group == r["mode"]]
        out[group] = {
            a: stats([r[a]["ms"] for r in selected]) for a in ("base", "candidate")
        }
        out[group]["within_pair_median_delta_ms"] = median(
            r["candidate"]["ms"] - r["base"]["ms"] for r in selected
        )
    (HERE / "paired.json").write_text(
        json.dumps(
            {"candidate": candidate, "base": BASE, "summary": out, "rows": rows},
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
