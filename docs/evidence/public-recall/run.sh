#!/bin/sh
# Run from the repository root.
set -eu
py=${PYTHON:-.venv/bin/python}
revision=${1:?pass a Git revision}
out=${2:?pass a fresh output directory}
mkdir "$out"
for split in dev validation; do
  for panel in v1 crosswalk v2; do
    "$py" scripts/run_public_baseline.py "$panel" "$split" collect --jobs 1 --revision "$revision" --out "$out"
    if [ "$panel" != v1 ]; then
      "$py" scripts/run_public_baseline.py "$panel" "$split" grade --out "$out"
    fi
  done
done
for split in final first-final archive-validation; do
  "$py" benchmarks/run.py --split "$split" --revision "$revision" --out "$out/v1-$split"
done
for stage in collect grade; do
  "$py" benchmarks/v2/run.py "$stage" --panel legacy --split final --jobs 1 --revision "$revision" --out "$out/crosswalk-final"
done
