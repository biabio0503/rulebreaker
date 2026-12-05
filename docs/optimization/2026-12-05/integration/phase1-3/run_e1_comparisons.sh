#!/bin/bash
set -eu
D="${D:-docs/optimization/2026-12-05/integration/phase1-3}"
mkdir -p "$D/logs"
E=docs/optimization/2026-12-05/experiments/SYM-02/e1
for phase in phase1 phase3 phase12; do
    base=ceb8405
    candidate=b307b88
    case "$phase" in
        phase1) base=8a7ac87 ;;
        phase3) base=b2bd696 ;;
        phase12) candidate=8bcce9e ;;
    esac
    for split in dev validation; do
        out="$D/comparison-e1/$phase-$split"
        .venv/bin/python "$E/collect_e1.py" --repo . --baseline "$base" --revision "$candidate" --split "$split" --out "$out"
        .venv/bin/python "$E/grade_e1.py" --repo . --out "$out"
    done
done
