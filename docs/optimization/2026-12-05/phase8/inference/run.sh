#!/usr/bin/env bash
# Run the frozen feature evaluators from the checkout of the candidate.
set -euo pipefail
revision=$(git rev-parse "${1:?candidate commit}^{commit}")
out=${2:?new evidence directory}
root=$(git rev-parse --show-toplevel)
cd "$root"
git diff --quiet "$revision" -- backend
opt=docs/optimization/2026-12-05
exp="$opt/experiments"
p="$root/.venv/bin/python"
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
mkdir "$out"
out=$(cd "$out" && pwd -P)
(
  cd "$opt"
  shasum -a 256 -c metrics/protocol-v1.sha256
  cd experiments/synthetic-v1
  shasum -a 256 -c manifest.sha256
) > "$out/protocol-checks.log"
git rev-parse "$revision" "$revision:backend" > "$out/revision.txt"
"$p" -B -c 'import pathlib, rulebreak; assert pathlib.Path(rulebreak.__file__).resolve().is_relative_to(pathlib.Path("backend").resolve())'
"$p" "$exp/SYM-02/e1/test_e1_score.py" . > "$out/scorer-controls.log" 2>&1
"$p" "$exp/synthetic-v1/verify.py" --split all --compile > "$out/corpus-check.log"
PYTHONPATH="$root/benchmarks" "$p" "$exp/audit_synthetic_v1.py" "$exp/synthetic-v1" > "$out/corpus-oracle.json"
for split in dev validation; do
  "$p" "$exp/SYM-02/e1/collect_e1.py" --repo . --revision "$revision" --split "$split" --out "$out/e1-$split"
  "$p" "$exp/SYM-02/e1/grade_e1.py" --repo . --out "$out/e1-$split"
  "$p" "$exp/LIVE-06/oracle.py" "$split" "$out/graph-$split"
done
for panel in dev validation fixed-dev fixed-validation public-dev; do
  case "$panel" in
    dev|validation) arms=(first integrated off symmetry exchange) ;;
    public-dev) arms=(symmetry exchange) ;;
    *) arms=(exchange) ;;
  esac
  "$p" "$exp/RESOURCE-04/capture.py" --panel "$panel" --out "$out/resource-$panel" --revision "$revision" --arms "${arms[@]}"
  "$p" "$exp/RESOURCE-04/grade.py" "$out/resource-$panel"
done
"$p" "$exp/COVERAGE-03/evaluate.py" collect "$out/coverage.json.gz"
"$p" "$exp/COVERAGE-03/evaluate.py" grade "$out/coverage.json.gz" > "$out/coverage.json"
"$p" "$exp/COVERAGE-03/check_frozen_panel.py" collect "$out/coverage-frozen.json.gz" --revision "$revision"
"$p" "$exp/COVERAGE-03/check_frozen_panel.py" grade "$out/coverage-frozen.json.gz" > "$out/coverage-frozen.json"
"$p" "$exp/CAUSE-01/measure.py" --repo . --mode both --analyzer rulebreak.verify.cause_analysis:analyze_causes --out "$out/cause.json" --require-exact
D="$out" bash "$opt/integration/phase1-3/run_supplement.sh" "$revision"
git diff --quiet "$revision" -- backend
