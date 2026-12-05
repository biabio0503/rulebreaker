#!/usr/bin/env bash
# Use the evaluator from this checkout and isolate product imports at the given revision.
set -eu
rev=$(git rev-parse "${1:?candidate commit}^{commit}")
out=${2:?fresh evaluation directory}
mkdir "$out"
out=$(cd "$out" && pwd)
{ time -p .venv/bin/python scripts/run_public_baseline.py all --revision "$rev" --jobs 1 --out "$out/capture"; } > "$out/run.log" 2>&1
.venv/bin/python scripts/summarize_public_baseline.py --out "$out/capture" --metrics "$out/metrics.json" >> "$out/run.log"
