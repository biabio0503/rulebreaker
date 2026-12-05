#!/bin/bash
set -eu
D="${D:-docs/optimization/2026-12-05/integration/phase1-3}"
mkdir -p "$D/logs"
E=docs/optimization/2026-12-05/experiments
P=.venv/bin/python
revision=$(git rev-parse "${1:?supply frozen candidate commit}")
export PYTHONUTF8=1
for arm in baseline final; do
    rev=$revision
    if [[ $arm = baseline ]]; then rev=ceb8405; fi
    if [[ $arm != baseline || ${2-} != resume-after-baseline ]]; then
        /usr/bin/time -p "$P" scripts/run_public_baseline.py all --revision "$rev" --jobs 1 --out "$D/$arm" > "$D/logs/e0-$arm.log" 2>&1
    fi
    "$P" scripts/summarize_public_baseline.py --out "$D/$arm" --metrics "$D/$arm.json"
done
"$P" "$E/COVERAGE-03/paired_cost.py" ceb8405 "$revision" > "$D/paired-cost.json"
for split in dev validation; do
    "$P" "$E/SYM-02/e1/collect_e1.py" --repo . --revision "$revision" --split "$split" --out "$D/e1-$split"
    "$P" "$E/SYM-02/e1/grade_e1.py" --repo . --out "$D/e1-$split"
done
"$P" "$E/COVERAGE-03/evaluate.py" collect "$D/coverage.json.gz"
"$P" "$E/COVERAGE-03/evaluate.py" grade "$D/coverage.json.gz" > "$D/coverage.json"
"$P" "$E/COVERAGE-03/check_frozen_panel.py" collect "$D/coverage-frozen.json.gz" --revision "$revision"
"$P" "$E/COVERAGE-03/check_frozen_panel.py" grade "$D/coverage-frozen.json.gz" > "$D/coverage-frozen.json"
"$P" "$E/CAUSE-01/measure.py" --repo . --mode both --analyzer rulebreak.verify.cause_analysis:analyze_causes --out "$D/cause.json" --require-exact
