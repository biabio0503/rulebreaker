#!/bin/bash
set -eu
D=docs/optimization/2026-12-05/phase7
p=.venv/bin/python
"$p" -m pytest -q benchmarks/v2/test_scoring.py
"$p" docs/optimization/2026-12-05/experiments/SYM-02/e1/test_e1_score.py .
.venv/bin/ruff check backend/rulebreak tests/test_phase7_precision.py "$D"/*.py
.venv/bin/ruff format --check backend/rulebreak tests/test_phase7_precision.py "$D"/*.py
.venv/bin/mypy backend/rulebreak
npm --prefix frontend run api:check
"$p" scripts/check_core_coverage.py .bootstrap/coverage.json
