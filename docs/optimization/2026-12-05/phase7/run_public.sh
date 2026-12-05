#!/bin/bash
set -eu
D=docs/optimization/2026-12-05/phase7
P=.venv/bin/python
rev=$(git rev-parse "${1:?frozen candidate SHA}")
shift
if [ "$#" -eq 0 ]; then set -- e0 baseline-repeat e0-repeat; fi
for entry in "$@"; do
    version=$rev
    if [ "$entry" = baseline-repeat ]; then version=885dd6f; fi
    { time -p "$P" scripts/run_public_baseline.py all --revision "$version" --jobs 1 --out "$D/$entry"; } > "$D/logs/$entry.log" 2>&1
    "$P" scripts/summarize_public_baseline.py --out "$D/$entry" --metrics "$D/$entry-metrics.json" >> "$D/logs/$entry.log"
done
