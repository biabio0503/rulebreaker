#!/usr/bin/env bash
# Reuse the frozen collectors and scorer from the audited integration report.
set -euo pipefail
revision=$(git rev-parse "${1:?product revision}^{commit}")
deps=${2:?absolute dependency-only Python 3.11}
scorer=${3:?absolute scorer Python 3.14.7}
work=${4:?new absolute work directory}
root=$(git rev-parse --show-toplevel)
cd "$root"
inputs=docs/submission-preparation/reproduction
(cd "$inputs" && shasum -a 256 -c SHA256SUMS)
"$deps" -I -c 'from importlib.util import find_spec; assert find_spec("rulebreak") is None'
"$scorer" -I -c 'import sys; assert sys.version_info[:3] == (3, 14, 7)'
bash docs/optimization/2026-12-05/phase7/run_e2.sh "$revision" "$deps" "$scorer" "$work"
SCORER_PYTHON="$scorer" bash "$work/commands/reviewed.sh" "$deps" "$root"
mkdir "$work/reference"
tar xzf "$inputs/phase5-comparison.tar.gz" -C "$work/reference"
"$scorer" "$work/commands/summarize.py" "$work/reference"
