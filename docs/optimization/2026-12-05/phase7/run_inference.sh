#!/bin/bash
set -eu
D=docs/optimization/2026-12-05/phase7
E=docs/optimization/2026-12-05/experiments
rev=$(git rev-parse "${1:?frozen candidate}")
test "$(git rev-parse "$rev:backend")" = "$(git rev-parse HEAD:backend)"
p=.venv/bin/python
for split in dev validation; do
    "$p" "$E/SYM-02/e1/collect_e1.py" --repo . --revision "$rev" --split "$split" --out "$D/e1-$split"
    "$p" "$E/SYM-02/e1/grade_e1.py" --repo . --out "$D/e1-$split"
    "$p" "$E/LIVE-06/oracle.py" "$split" "$D/graph-$split"
done
for split in dev validation fixed-dev fixed-validation public-dev; do
    "$p" "$E/RESOURCE-04/capture.py" --panel "$split" --out "$D/resource-$split" --revision "$rev" --arms exchange
    "$p" "$E/RESOURCE-04/grade.py" "$D/resource-$split"
done
for split in dev validation public-dev; do
    "$p" "$E/RESOURCE-04/capture.py" --panel "$split" --out "$D/overlap-$split" --revision "$rev" --arms symmetry
    "$p" "$E/RESOURCE-04/grade.py" "$D/overlap-$split"
done
"$p" "$E/COVERAGE-03/evaluate.py" collect "$D/coverage.json.gz"
"$p" "$E/COVERAGE-03/evaluate.py" grade "$D/coverage.json.gz" > "$D/coverage.json"
"$p" "$E/COVERAGE-03/check_frozen_panel.py" collect "$D/coverage-frozen.json.gz" --revision "$rev"
"$p" "$E/COVERAGE-03/check_frozen_panel.py" grade "$D/coverage-frozen.json.gz" > "$D/coverage-frozen.json"
"$p" "$E/CAUSE-01/measure.py" --repo . --mode both --analyzer rulebreak.verify.cause_analysis:analyze_causes --out "$D/cause.json" --require-exact
D="$D" bash docs/optimization/2026-12-05/integration/phase1-3/run_supplement.sh "$rev"
