#!/usr/bin/env bash
# Repeat release artifact checks when only the reference notice has changed.
set -euo pipefail
: "${OUT:?}" "${RULEBREAK_UV:?}" "${RULEBREAK_PYTHON:?}" "${UV_CACHE_DIR:?}" "${NPM_NOTICE_CACHE:?}" "${npm_config_cache:?}" "${CANDIDATE:?}"
[[ "$(git rev-parse HEAD)" == "$CANDIDATE" ]]
export UV_OFFLINE=1 npm_config_offline=true
mkdir -p "$OUT" .bootstrap
[[ ! -e "$OUT/package-status.tsv" ]]
run() {
  local label=$1 code=0
  shift
  "$@" > "$OUT/$label.log" 2>&1 || code=$?
  printf '%s\t%s\n' "$label" "$code" >> "$OUT/package-status.tsv"
  echo "$label exit $code"
}
run changed-files git diff --name-status 8a8e5d3626a7b24acadc58700a70723f59b58a45 "$CANDIDATE"
run build-web npm --prefix frontend run build
run inventory .venv/bin/python scripts/oss_inventory.py --check
run python-originals .venv/bin/python scripts/license_python_sources.py --check --offline
run npm-originals .venv/bin/python scripts/license_npm_sources.py --cache "$NPM_NOTICE_CACHE" --npm-cache "$npm_config_cache"
run build-python "$RULEBREAK_UV" build --offline --python "$RULEBREAK_PYTHON" --out-dir .bootstrap/dist
run shipped-notices .venv/bin/python scripts/check_license_artifacts.py --frontend frontend/dist --python-dist .bootstrap/dist
run source-zip git archive --format=zip -o .bootstrap/candidate.zip "$CANDIDATE"
run release-audit .venv/bin/python scripts/audit_tree.py --ref "$CANDIDATE" --zip .bootstrap/candidate.zip --release
run distribution-digests shasum -a 256 .bootstrap/dist/* frontend/dist/THIRD_PARTY_LICENSES.md .bootstrap/candidate.zip
awk -F '\t' '$2!="0" {failed=1} END {exit failed}' "$OUT/package-status.tsv"
