#!/bin/bash
# Execute independently reportable checks and retain every exit code.
set -u
D="${D:-docs/optimization/2026-12-05/integration/phase1-3}"
mkdir -p "$D/logs"
E=docs/optimization/2026-12-05/experiments
p=.venv/bin/python
REV=$(git rev-parse "${1:?supply the tested revision}")
mkdir -p .bootstrap/dist
results="$D/logs/quality-status.tsv"
run() {
    local name=$1
    shift
    { printf '%q ' "$@"; echo; } > "$D/logs/$name.log"
    "$@" >> "$D/logs/$name.log" 2>&1
    local code=$?
    printf '%s\t%s\n' "$name" "$code" >> "$results"
}
run python-suite "$p" -m pytest -q --cov=rulebreak --cov-branch --cov-report=term --cov-report=json:.bootstrap/coverage.json
run scorer-e0 "$p" -m pytest -q benchmarks/v2/test_scoring.py
run scorer-e1 "$p" "$E/SYM-02/e1/test_e1_score.py" .
run branch-coverage "$p" scripts/check_core_coverage.py .bootstrap/coverage.json
run python-lint .venv/bin/ruff check .
run python-format .venv/bin/ruff format --check .
run mypy .venv/bin/mypy backend/rulebreak
run api-schema npm --prefix frontend run api:check
run frontend-format npm --prefix frontend run format:check
run frontend-lint npm --prefix frontend run lint
run typescript npm --prefix frontend run typecheck
run frontend-unit npm --prefix frontend test -- --run
run frontend-build npm --prefix frontend run build
run form-roundtrip "$p" scripts/check_form_roundtrip.py
run inventory "$p" scripts/oss_inventory.py --check
run python-licenses "$p" scripts/license_python_sources.py --check --offline
run npm-licenses "$p" scripts/license_npm_sources.py --cache "$PWD/.npm-cache/rulebreak-notices" --npm-cache "$PWD/.npm-cache"
run package "$RULEBREAK_UV" build --offline --python "$RULEBREAK_PYTHON" --out-dir "$PWD/.bootstrap/dist"
run notices "$p" scripts/check_license_artifacts.py --frontend frontend/dist --python-dist .bootstrap/dist
run archive git archive --format=zip -o .bootstrap/product.zip "$REV"
run release-audit "$p" scripts/audit_tree.py --ref "$REV" --zip .bootstrap/product.zip --release --output "$D/product-audit.json"
for board in examples/*/model.yaml; do
    name=$(basename "$(dirname "$board")")
    run "example-$name" "$p" -m rulebreak.verify "$board"

done
run protected-examples "$p" "$D/check_examples.py"
run receipts "$p" "$E/SYM-02/e0/receipts.py" . docs/optimization/2026-12-05/capture "$D/receipts.json"
run explanations "$p" scripts/audit_public_explanations.py "$D/final" "$D/explanations.json"
run packets "$p" scripts/check_public_packets.py --root . --out "$D/final" --packets-out "$D/studio.jsonl.gz"
run studio node frontend/scripts/check-explanation.mjs "$D/studio.jsonl.gz"
