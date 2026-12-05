#!/usr/bin/env bash
# Dedicated dependency-only Python and separate frozen scorer environment.
set -euo pipefail
revision=$(git rev-parse "${1:?candidate commit}^{commit}")
dep_python=${2:?absolute dependency-only Python 3.11}
scorer=${3:?absolute scorer Python 3.14.7}
out=${4:?new E2 work directory}
dest=${5:?new E2 evidence directory}
root=$(git rev-parse --show-toplevel)
cd "$root"
opt=docs/optimization/2026-12-05
export PYTHONDONTWRITEBYTECODE=1
"$dep_python" -I -c 'from importlib.util import find_spec; assert find_spec("rulebreak") is None'
"$scorer" -I -c 'import sys; assert sys.version_info[:3] == (3, 14, 7)'
scratch=$(mktemp -d)
for pair in synthetic-v1:synthetic supplement:supplement reviewed-only:reviewed; do
  ref="$scratch/${pair#*:}"
  mkdir "$ref"
  git show "684dfdf:$opt/experiments/EXPAND-05/${pair%:*}/run.tar.gz" | tar xzf - -C "$ref"
done
bash "$opt/phase7/run_e2.sh" "$revision" "$dep_python" "$scorer" "$out"
SCORER_PYTHON="$scorer" bash "$out/commands/reviewed.sh" "$dep_python" "$root"
"$scorer" "$out/commands/summarize.py" "$scratch"
mkdir "$dest"
cp "$out/summary.json" "$dest/summary.json"
COPYFILE_DISABLE=1 tar czf "$dest/raw.tar.gz" -C "$out" synthetic/e2 synthetic/review supplement/raw supplement/scored.json supplement/aggregate.json supplement/reviewed-only/raw supplement/reviewed-only/assessment supplement/reviewed-only/opportunities.json supplement/MANIFEST.sha256
