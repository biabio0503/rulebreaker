"""Interleave the same two frozen V1 workers over the 120 public inputs."""

import argparse
import gzip
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "benchmarks"))
from run import detect


def main(before, after):
    versions = (before.resolve(), after.resolve())
    with tempfile.TemporaryDirectory() as scratch:
        for split in ("dev", "validation"):
            corpus = Path(__file__).resolve().parent / "before" / f"v1-{split}"
            packets = json.loads(
                gzip.decompress((corpus / "evidence.json.gz").read_bytes())
            )
            for idx, (key, packet) in enumerate(sorted(packets.items())):
                source = (ROOT / "benchmarks/mutations" / (key + ".yaml")).read_text()
                stats = {"elapsed_ms", "peak_rss_bytes"}
                expected = {k: v for k, v in packet.items() if k not in stats}
                for version in (1, 0) if idx % 2 else (0, 1):
                    actual = detect(source, versions[version], scratch)
                    assert json.dumps(
                        {k: v for k, v in actual.items() if k not in stats},
                        sort_keys=True,
                    ) == json.dumps(expected, sort_keys=True)
                    print(
                        json.dumps(
                            {
                                "id": key,
                                "version": version,
                                **{k: actual[k] for k in sorted(stats)},
                            }
                        ),
                        flush=True,
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    main(args.before, args.after)
