# T-04 local API, SQLite and process gate

Baseline checkout on codex/dev. Fixture compiler derived from T-02. Environment macOS arm64, CPython 3.11.18, FastAPI 0.165.1, Pydantic 2.14.4, Uvicorn 0.55.0. Acceptance tests were written before the adapter and failed at collection with the missing module ([initial output](before-api.log)).

## Executed acceptance

- `.venv/bin/python -m pytest -q tests/test_versions.py tests/test_jobs.py` exited 0 with 8 passed, 0 skipped. The installed Starlette emits one deprecation warning for its httpx-based test client. [Final output](versions-jobs.log)
- `.venv/bin/ruff check backend/rulebreak/{api,storage,worker} tests/{test_versions,test_jobs,smoke_api}.py` and `ruff format --check` exited 0. `.venv/bin/mypy backend/rulebreak/{api,storage,worker}` exited 0 for 9 files.
- Tests cover empty, example and cloned projects, creating and reading immutable revisions, two concurrent writers, stale/cross-project parents, invalid draft rollback, restore as a new version, persisted reload and form round trip. Rejected origins/hosts, chunked oversized JSON and post-decode YAML size limits are checked through the API. One target is accepted for a concurrent save and the other receives HTTP 409.
- Spawned child PID differs from API PID. Successful results and hashes survive restart. A cancelled RUNNING process releases its slot in under 2 seconds. Capacity rejects additional work. The time budget produces PARTIAL. Handler exceptions, abnormal process termination and an orphaned run after restart produce FAILED. Worker diagnostics omit exception content. These tests use explicit test handlers; T-05–T-08 integrate the product algorithms.
- `.venv/bin/python tests/smoke_api.py` initially failed to bind the loopback socket in the desktop sandbox. With loopback execution approval it exited 0, serving real Uvicorn HTTP, creating all three examples, loading each revision, and validating AST → YAML round trips.

| Example | Saved/re-rendered canonical SHA-256 | Goldens |
| --- | --- | ---: |
| club-attendance | b46528aa4e8c81f83da585719b3d8c0f2166f069a22e480e85b0aa153d686b04 | 5 |
| quest-receipt | 242bc555e882c738e9c8a1b6b3b99f3313096a7be60765f6f19f04ad38ed5117 | 3 |
| volunteer-points | 22f80087d3f43e5f3a0f31327603681de73ec5bebb018960b34607307f59dd4d | 3 |

## Review and retest

Worker completion now also compares the monotonic deadline inside the child before writing its result. This prevents a completion in the interval between supervisor polls from recording success after its deadline. The worker and version suites were rerun after this change.

Initial fixture loading used a source-checkout path. Added the example files to setuptools wheel data and a local installation-data fallback. In a clean temporary source copy, `uv build --offline --wheel` succeeded. First installing the wheel by asking the offline resolver for unpinned dependencies failed on cache availability. With `uv sync --offline --locked --no-install-project` followed by `uv pip install --offline --no-deps <wheel>`, the new venv loaded every bundled example from the wheel and gave the three hashes and golden counts above. The API contract is in [docs/api-v1.md](../../api-v1.md). Full browser, patch application, and submission gates are tracked separately.
