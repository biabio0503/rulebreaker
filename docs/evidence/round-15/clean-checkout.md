# Fresh checkout · 2026-12-04 KST

Commit 5235ee5d95f85f096163585ba1eb09ac5c3348c4, branch codex/dev. Independent local clone with git clone --no-local. Fresh .bootstrap, .venv and frontend/node_modules. The host provided the Python 3.11.18 executable, Node 24.22.0, npm 11.19.1, package download caches and the installed Chromium binary. No installed project package or previous SQLite database was copied. macOS arm64 / Apple M4.

The default sandbox blocked the public dependency registries. With network approval, the README commands installed uv 0.13.12 with pip, synced the locked dev dependencies, and ran npm ci in both frontend and the isolated OpenAPI generator.

| Check | Observed result |
| --- | --- |
| Ruff check and format | exit 0, 101 Python files formatted |
| mypy backend/rulebreak | exit 0, 41 files |
| pytest with branch coverage | 230 passed, 0 skipped, one Starlette TestClient deprecation warning |
| Pure core branch gate | 565 / 614, 92.02% |
| npm run format:check, api:check, lint, typecheck | each exit 0 |
| Vitest and production build | 4 passed; JS/CSS + THIRD_PARTY_LICENSES.md emitted |
| npx playwright install chromium; npx playwright test | 22 passed, 0 skipped, 39.2s, both viewports |
| git status --porcelain after full suite | empty |
| README servers with default ports | uvicorn on 127.0.0.1:8000 and npm run dev on 127.0.0.1:5173; frontend and proxied API health returned 200 |
| All three projects via the frontend proxy | engine 0.1.1 and D=8 yielded visited states 42, 9, 65 and gaps 40, 90, 0 |

[Python output](clean-pytest.log) · [Actual branch counts](clean-branches.log) · [Browser output](clean-browser.log). CI-equivalent commands ran locally. The remote branch was not pushed and a hosted GitHub Actions result was not observed.

## Independent archive extraction

A second empty directory received a ZIP made with `git archive` at the above commit. The archive contained 250 Git files. The byte-for-byte audit and the secret/path scan passed. The separate release check exited 1 with the single finding `LICENSE: missing_release_file`. [Source audit](candidate-tree.json) · [Release audit](candidate-release.json)

Fresh Python and npm dependency directories were created inside the extracted tree. The same README launch yielded the same three results. Python tests passed 230/230 with one deprecation warning, core branches 565/614, the production frontend built, and Chromium passed 22/22 in 38.5 s. The local path prefix in the test logs has been replaced with a placeholder. [README startup and results](zip-readme.log) · [Python](zip-pytest.log) · [Branch gate](zip-branches.log) · [Browser](zip-browser.log)

An exported club verification follows the actual hunt from the new clone's README session through patch synthesis and fresh verification. The report contract was validated after export. The first ad hoc collection attempt ran via Python stdin, which a macOS spawned worker could not re-import. The file-based entry point succeeded. [JSON export](../round-13/club-verification.json) · [Markdown export](../round-13/club-verification.md)
