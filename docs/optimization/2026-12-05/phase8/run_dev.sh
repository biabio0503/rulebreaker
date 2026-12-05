#!/usr/bin/env bash
set -eu
rev=$(git rev-parse "${1:?candidate revision}")
out=${2:?fresh development output directory}
for panel in v1 crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" dev collect --revision "$rev" --jobs 1 --out "$out"
done
for panel in crosswalk v2; do
    .venv/bin/python scripts/run_public_baseline.py "$panel" dev grade --revision "$rev" --jobs 1 --out "$out"
done
