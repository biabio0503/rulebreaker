#!/bin/bash
set -eu
repo=$(pwd)
D="${D:-$repo/docs/optimization/2026-12-05/integration/phase1-3}"
mkdir -p "$D"
D=$(cd "$D" && pwd)
src="$repo/docs/optimization/2026-12-05/experiments/SYM-02/controls"
p="$repo/.venv/bin/python"
rev=$(git rev-parse "${1:?product commit}")
scratch=$(mktemp -d)
(cd "$src" && shasum -a 256 -c archive.sha256)
tar xzf "$src/evaluator.tar.gz" -C "$scratch"
cd "$scratch"
shasum -a 256 -c manifest.sha256
shasum -a 256 -c scorer.sha256
"$p" check_controls.py --reference-dir "$repo/benchmarks"
for split in dev test; do
    for strategy in off dependency; do
        file="$D/symmetry-$split-$strategy"
        "$p" collect_controls.py --split "$split" --strategy "$strategy" --backend "$repo/backend" --python "$p" --revision "$rev" --output "$file.json.gz"
        digest=$(shasum -a 256 "$file.json.gz" | cut -d' ' -f1)
        "$p" grade_controls.py "$file.json.gz" --sha256 "$digest" --reference-dir "$repo/benchmarks" --out "$file.json"
    done
done
