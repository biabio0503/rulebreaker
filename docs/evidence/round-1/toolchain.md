# T-01 development environment, 2026-12-04 KST

The initial environment had Homebrew Python 3.12–3.14 and Node 24.22.0. Installed uv 0.13.12 into a disposable venv, then installed CPython 3.11.18 under the ignored local interpreter directory. The dev environment was resolved and built with `uv sync --extra dev --python <python3.11>`. PyPI dependency archives and hashes are in uv.lock. The isolated build uses setuptools 83.0.0. Node dependencies and integrity hashes are in frontend/package-lock.json. The supported and locally verified development Node major is 24.

## Clean installation check

A fresh temporary directory received the T-01 packaging/config files, the package initializer and toolchain tests. Both Python and Node packages were installed from their lock files using already downloaded package caches. [Command output](toolchain-clean.log) includes installation, import, lint, type checking, tests and an HTML shell build. Temporary directory and user-home paths are normalized for publication. This check covers setup only. Full clean checkout and archive verification are T-15.

## Failures and retests

- Sandboxed PyPI/npm downloads failed at DNS lookup. Retried the same installations with network approval. The clean reinstall completed offline.
- Initial browser probe attempted the private Playwright module path playwright-core/browsers.json and returned ERR_PACKAGE_PATH_NOT_EXPORTED. Retried using Chromium's public executablePath and launch methods. The sandboxed browser process exited with a macOS MachPortRendezvous permission error (1100). With approval the headless browser reported `Browser smoke 156.0.8078.4 about:blank` and exited 0. Product browser workflows remain separate.
- Initial `npm run format:check` returned 2 on the still-empty src directory. Changed the command to check the project root with an explicit generated-files ignore list. Ran Prettier, lint, tsc, Vitest (1 pass) and build again, all exit 0.
- Added CI and a coverage JSON reader gating on covered versus total *branches* in core modules. Ran the helper against exact-threshold, below-threshold and zero-branch fixtures. `.venv/bin/python -m pytest -q tests/test_toolchain.py` reported 2 passed. Ruff and mypy on the helper passed. Remote CI and release-level branch coverage have not yet been measured.
- npm 11 reported that the optional macOS package fsevents includes an installation script. The default script policy remained active and the verified builds/tests passed.
