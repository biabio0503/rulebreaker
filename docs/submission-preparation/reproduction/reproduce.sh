#!/usr/bin/env bash
# Run from the submission checkout with its .venv and frontend dependencies installed.
# Arguments: new output directory, dependency-only Python 3.11, scorer Python 3.14.7
set -euo pipefail
out=${1:?fresh output directory}
dep_python=${2:?absolute path to dependency-only Python 3.11}
scorer=${3:?absolute path to Python 3.14.7}
mkdir "$out"
out=$(cd "$out" && pwd)
checkout=$(git rev-parse --show-toplevel)
script_dir=$(cd "$(dirname "$0")" && pwd)
cd "$checkout"
py="$checkout/.venv/bin/python"
rev=74fdb466b1ad75571c44aa0057cf5d0c79597365
p=docs/optimization/2026-12-05/phase8
b=docs/optimization/2026-12-05/phase9-event-benchmark
export PYTHONDONTWRITEBYTECODE=1
git diff --exit-code "$rev" -- backend benchmarks frontend/src ':(exclude,glob)benchmarks/**/*.md'
(cd "$p" && shasum -a 256 -c SHA256SUMS)
(cd "$p/inference" && shasum -a 256 -c MANIFEST.sha256)
(cd "$b" && shasum -a 256 -c INPUTS.sha256 && shasum -a 256 -c RESULTS.sha256)

mkdir "$out/e0"
"$dep_python" -B scripts/run_public_baseline.py all --revision "$rev" --jobs 1 --out "$out/e0/capture"
"$dep_python" -B scripts/summarize_public_baseline.py --out "$out/e0/capture" --metrics "$out/e0/metrics.json"
"$py" -B "$p/compare_runs.py" "$p/public-final/capture" "$out/e0/capture" > "$out/e0/comparison.json"
"$py" -B scripts/audit_public_explanations.py "$out/e0/capture" "$out/e0/explanations.json"
"$py" -B scripts/check_public_packets.py --root . --out "$out/e0/capture" --packets-out "$out/studio.jsonl.gz"
node frontend/scripts/check-explanation.mjs "$out/studio.jsonl.gz" > "$out/studio.json"

"$py" -B "$b/author/build.py" --out "$out/authored"
diff -rq "$b/inputs/models" "$out/authored/inputs/models"
diff -rq "$b/inputs/contracts" "$out/authored/inputs/contracts"
for name in cases author-certificates family-policies source-register; do
    cmp "$b/oracle/$name.json" "$out/authored/oracle/$name.json"
done
"$py" -B "$b/runner/fingerprint.py" --check
"$py" -B "$b/scoring/preflight.py" --out "$out/preflight.json"
cmp "$out/preflight.json" "$b/grades/preflight.json"
"$py" -B "$b/analysis/certify.py" > "$out/split-audit.json"
cmp "$out/split-audit.json" "$b/oracle/split-audit.json"
"$py" -B "$b/scoring/test_evidence.py"
"$py" -B "$b/analysis/test_metrics.py"
"$py" -B "$b/analysis/metrics.py" > "$out/event-metrics.json"
cmp "$out/event-metrics.json" "$b/metrics.json"
for tag in first repeat; do
    "$dep_python" -B "$b/runner/collect.py" --out "$out/event-$tag"
    "$dep_python" -B "$b/runner/compare.py" "$b/raw/$tag" "$out/event-$tag" --out "$out/event-$tag/comparison.json"
    "$dep_python" -B "$b/scoring/grade.py" "$out/event-$tag" "$out/event-$tag/grades.json.gz"
    "$py" -B "$script_dir/compare_packets.py" "$b/grades/$tag.json.gz" "$out/event-$tag/grades.json.gz" event > "$out/event-$tag/grade-comparison.json"
done

bash "$p/inference/run.sh" "$rev" "$out/inference"
"$py" -B "$p/inference/compare.py" "$out/inference" "$p/inference/evidence" "$out/inference/comparison.json"
"$py" -B "$script_dir/compare_packets.py" "$p/inference/evidence" "$out/inference" e1 > "$out/inference/raw-comparison.json"
bash "$script_dir/e2.sh" "$rev" "$dep_python" "$scorer" "$out/e2-work"
"$py" -B "$script_dir/compare_packets.py" "$p/inference/e2" "$out/e2-work" e2 > "$out/e2-work/raw-comparison.json"
