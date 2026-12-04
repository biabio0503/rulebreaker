#!/bin/sh
# Supply a populated uv and npm cache, Python 3.11, Node 24 and uv.
set -eu
repo=$(git rev-parse --show-toplevel)
cd "$repo"
install_dir=$(mktemp -d)
trap 'rm -rf "$install_dir"' EXIT
uv_bin=${RULEBREAK_UV:-uv}
python_bin=${RULEBREAK_PYTHON:-python3.11}
export UV_CACHE_DIR=${UV_CACHE_DIR:-"$repo/.uv-cache"}
export npm_config_cache=${npm_config_cache:-"$repo/.npm-cache"}
export UV_OFFLINE=1 npm_config_offline=true
git ls-files -z -- backend examples frontend docs/third-party docs/parallel LICENSES LICENSE README.md REFERENCES.md THIRD_PARTY_NOTICES.md pyproject.toml uv.lock |
    rsync -a --from0 --files-from=- ./ "$install_dir/"
cd "$install_dir"
"$uv_bin" sync --locked --extra dev --offline --python "$python_bin"
npm ci --offline --no-audit --no-fund --prefix frontend
npm run build --prefix frontend
.venv/bin/python "$repo/scripts/audit_offline_api.py"
