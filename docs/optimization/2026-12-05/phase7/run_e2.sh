#!/bin/bash
set -eu
# Repo with the audited integration report and Phase 5 objects, dependency-only Python,
# Python for the scorer, and a fresh output directory. No checkout of labels in backend.
repo=$(pwd)
rev=$(git rev-parse "${1:?candidate revision}")
p=${2:?dependency-only Python}
scorer=${3:?scorer Python}
out=${4:?fresh output directory}
mkdir "$out"
out=$(cd "$out" && pwd)
report=docs/optimization/2026-12-05/integration/phase4-6/e2
git show "2b1a623:$report/raw.tar.gz" | tar xzf - -C "$out" commands/primary.sh commands/reviewed.sh commands/summarize.py synthetic/synthetic_v1.py synthetic/review_rules.py supplement/PROTOCOL.md supplement/protocol.sha256 supplement/fixtures supplement/scripts supplement/reviewed-only/PROTOCOL.md supplement/reviewed-only/protocol.sha256 supplement/reviewed-only/scripts provenance/phase5-original-supplement.sha256 intermediate/comparison.json
mkdir -p "$out/supplement/reviewed-only/raw" "$out/supplement/reviewed-only/assessment"
export SCORER_PYTHON="$scorer"
bash "$out/commands/primary.sh" "$p" "$repo" "$rev"
