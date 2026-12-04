"""Run E2E requests against real persistence in an isolated temporary directory."""

import os
import tempfile
from pathlib import Path

import uvicorn

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="rulebreak-e2e-") as directory:
        os.environ["RULEBREAK_DB_PATH"] = str(Path(directory) / "projects.sqlite")
        uvicorn.run("rulebreak.api.main:app", host="127.0.0.1", port=8011)
