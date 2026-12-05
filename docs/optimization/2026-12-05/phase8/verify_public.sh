#!/usr/bin/env bash
set -eu
run_dir=${1:?completed run directory containing capture and metrics.json}
out=${2:?fresh audit directory}
mkdir "$out"
opt=docs/optimization/2026-12-05
p=.venv/bin/python
"$p" scripts/audit_public_explanations.py "$run_dir/capture" "$out/explanations.json"
"$p" scripts/check_public_packets.py --root . --out "$run_dir/capture" --packets-out "$out/studio.jsonl.gz"
cp "$run_dir/capture/studio-parity.json" "$out/packets.json"
node frontend/scripts/check-explanation.mjs "$out/studio.jsonl.gz" > "$out/studio.json"
"$p" "$opt/phase8/compare_runs.py" "$opt/phase7/e0" "$run_dir/capture" > "$out/phase7.json"
"$p" "$opt/phase8/compare_runs.py" "$opt/capture" "$run_dir/capture" > "$out/original.json"
