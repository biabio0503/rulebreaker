#!/usr/bin/env bash
# Run from a clean, detached candidate checkout. OUT is an empty evidence directory.
set -euo pipefail
: "${OUT:?Set OUT to the evidence directory}"
: "${RULEBREAK_UV:?Set RULEBREAK_UV to uv}"
: "${RULEBREAK_PYTHON:?Set RULEBREAK_PYTHON to Python 3.11}"
: "${UV_CACHE_DIR:?Set UV_CACHE_DIR to the populated locked cache}"
: "${npm_config_cache:?Set npm_config_cache to the npm tarball cache}"
: "${NPM_NOTICE_CACHE:?Set NPM_NOTICE_CACHE to cached original notices}"
: "${CANDIDATE:?Set CANDIDATE to the tested commit}"
[[ $(git rev-parse HEAD) == "$CANDIDATE" ]]
export UV_OFFLINE=1 npm_config_offline=true NO_COLOR=1
mkdir -p "$OUT" .bootstrap
p=.venv/bin/python
batch=${1:?Specify static, python, browser or install}
status="$OUT/$batch-status.tsv"
if [[ -e "$status" ]]; then echo "Use a new evidence directory for a repeat" >&2; exit 2; fi
run() {
  local name=$1 code=0
  shift
  "$@" >"$OUT/$name.log" 2>&1 || code=$?
  printf '%s\t%s\n' "$name" "$code" >> "$status"
  printf '%s exit %s\n' "$name" "$code"
}
case $batch in
  python)
    run python-suite "$p" -m pytest -q --cov=rulebreak --cov-branch --cov-report=term --cov-report=json:.bootstrap/coverage.json
    run core-coverage "$p" scripts/check_core_coverage.py .bootstrap/coverage.json
    run scorer-e0 "$p" -m pytest -q benchmarks/v2/test_scoring.py
    run scorer-e1 "$p" docs/optimization/2026-12-05/experiments/SYM-02/e1/test_e1_score.py .
    ;;
  browser)
    run browser-full sh scripts/check_offline_browser.sh
    ;;
  install)
    run clean-install-and-api sh scripts/audit_offline_install.sh
    run live-api "$p" tests/smoke_api.py
    ;;
  static)
    run python-lint .venv/bin/ruff check .
    run python-format .venv/bin/ruff format --check .
    run mypy .venv/bin/mypy backend/rulebreak
    run api-schema env RULEBREAK_PYTHON="$PWD/.venv/bin/python" npm --prefix frontend run api:check
    run frontend-format npm --prefix frontend run format:check
    run frontend-lint npm --prefix frontend run lint
    run frontend-types npm --prefix frontend run typecheck
    run frontend-unit env RULEBREAK_PYTHON="$PWD/.venv/bin/python" npm --prefix frontend test -- --run
    run frontend-build npm --prefix frontend run build
    run form-roundtrip "$p" scripts/check_form_roundtrip.py
    for model in examples/*/model.yaml; do
      name=$(basename "$(dirname "$model")")
      run "cli-$name" "$p" -m rulebreak.verify "$model"
    done
    run protected-examples "$p" docs/optimization/2026-12-05/integration/phase1-3/check_examples.py
    run inventory "$p" scripts/oss_inventory.py --check
    run python-originals "$p" scripts/license_python_sources.py --check --offline
    run npm-originals "$p" scripts/license_npm_sources.py --cache "$NPM_NOTICE_CACHE" --npm-cache "$npm_config_cache"
    run package "$RULEBREAK_UV" build --offline --python "$RULEBREAK_PYTHON" --out-dir .bootstrap/dist
    run shipped-notices "$p" scripts/check_license_artifacts.py --frontend frontend/dist --python-dist .bootstrap/dist
    run archive git archive --format=zip -o .bootstrap/candidate.zip "$CANDIDATE"
    run release-audit "$p" scripts/audit_tree.py --ref "$CANDIDATE" --zip .bootstrap/candidate.zip --release
    run legacy-receipts "$p" docs/optimization/2026-12-05/experiments/SYM-02/e0/receipts.py . docs/optimization/2026-12-05/capture "$OUT/legacy-receipts.json"
    ;;
  *) echo "Unknown batch: $batch" >&2; exit 2;;
esac
awk -F '\t' '$2 != "0" {failed=1} END {exit failed}' "$status"
