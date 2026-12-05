# Reproducing the supplementary controls

Use the repository's Python 3.11 environment. The exact preregistered evaluator, keys generator and scoring controls are distributed as a source archive. The individually readable source files are also retained at commit 630fed5. Run the evaluator from a freshly extracted copy. Product imports occur in a fresh isolated interpreter in an empty working directory behind the existing benchmark read and network audit fence. Only anonymous game text enters stdin. The branch or checkout under --backend selects the product to evaluate. This evaluator runs each model once in catalog order, with the cost of the evaluator's additional family serialization included in worker timings. Its reported latency is observational; no speedup claim follows.

```sh
shasum -a 256 -c archive.sha256
SYM_RUN=$(mktemp -d)
tar xzf evaluator.tar.gz -C "$SYM_RUN"
cd "$SYM_RUN"
mkdir raw
shasum -a 256 -c manifest.sha256
shasum -a 256 -c scorer.sha256
python3 check_controls.py --reference-dir "$REPO/benchmarks"
python3 collect_controls.py --split dev --strategy prefix --backend "$REPO/backend" --python "$VENV/bin/python" --revision "$REVISION" --output raw/new-run.json.gz
python3 grade_controls.py raw/new-run.json.gz --sha256 "$PRINTED_RAW_SHA" --reference-dir "$REPO/benchmarks" --out raw/new-run-summary.json
```

Inspect the summaries' counts, including errors before interpreting zero warnings. The raw SHA is printed after the complete split closes. Collection and grading each reject overwriting an existing output. Grade checks input count, canonical input SHA for every row and the registered catalog hash. The scorer verifies the property expectation as a predicate and the witness expected/actual as directly observed peer/outlier scalar values on the same pre-state and actor, then checks the differential against the independent normative transition. A permission warning in a given direction must agree with the registered guard in that direction throughout the reachable contexts in its scope. check_controls.py covers corrupt actor, frame, first step, cause, expected, permanent-ban and sibling evidence, plus exhaustive registration reachability.

The first fixed-baseline run used a C locale. Python could not decode the local virtual environment's editable-install path, so every process failed before importing the engine. The separately hashed UTF-8 rerun is the usable baseline. The initial prefix prototype's symmetry and observation modules have the exact bytes of commit 5d788ef. A second prefix run directly from a 3b9230a source archive matched its complete result and family lists on all 18 models. AST and combined trials use the same immutable archive. Cost comparisons from these single passes are descriptive.
