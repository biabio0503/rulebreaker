#!/bin/sh
# Run from the repository root, using a fresh output directory for each revision.
set -eu
revision=$(git rev-parse --verify "$1^{commit}")
destination=$2
for panel in crosswalk v2
do
  .venv/bin/python scripts/run_public_baseline.py "$panel" dev collect --revision "$revision" --jobs 1 --out "$destination"
  .venv/bin/python scripts/run_public_baseline.py "$panel" dev grade --jobs 1 --out "$destination"
done
