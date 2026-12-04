# Dependency advisory checks

2026-12-04 KST, macOS arm64. Python 3.11.18, Node 24.22.0. Registries were queried with network approval after sandboxed DNS/cache errors. Scans describe advisories returned on that date.

| Working directory and command | Result |
| --- | --- |
| repository, .venv/bin/pip-audit --local --skip-editable --progress-spinner off | exit 0, no known vulnerabilities in installed dependencies |
| frontend/scripts/contracts, npm audit --json | exit 0, 33 dependencies, 0 advisories |
| frontend, initial npm audit --json | exit 1, 8 moderate, 0 high or critical |
| frontend, after typescript-eslint 8.74.0 | exit 1, 2 moderate via eslint/minimatch |
| frontend, after eslint 10.16.0 | exit 0, 178 dependencies, 0 advisories |
| frontend, lint/typecheck/unit/build after both fixes | exit 0, four unit tests passed |

Only the affected lint tooling was updated. The build produced bundled third-party license text. A final scan and inventory check apply to the release-candidate locks.
