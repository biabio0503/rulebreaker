"""Run a real Uvicorn loopback server against a disposable SQLite database."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


def call(url: str, data: dict[str, Any] | None = None) -> Any:
    request = Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=2) as response:
        return json.load(response)


def main() -> None:
    """Create, reopen and compare each fixture over the real HTTP transport."""
    with tempfile.TemporaryDirectory() as temp, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.listen()
        with subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "rulebreak.api.main:app",
                "--fd",
                str(listener.fileno()),
                "--log-level",
                "warning",
            ],
            pass_fds=(listener.fileno(),),
            env=os.environ | {"RULEBREAK_DB_PATH": str(Path(temp) / "data.sqlite3")},
        ) as child:
            try:
                base = f"http://127.0.0.1:{port}/api/v1"
                deadline = time.monotonic() + 8
                while True:
                    try:
                        assert call(base + "/health")["status"] == "ok"
                        break
                    except (TimeoutError, URLError):
                        if child.poll() is not None or time.monotonic() >= deadline:
                            raise
                        time.sleep(0.05)
                for case in call(base + "/examples"):
                    project = call(
                        base + "/projects",
                        {"name": case["name"], "example_id": case["id"]},
                    )
                    rev = call(base + "/revisions/" + project["head_id"])
                    result = call(base + "/render-model", {"ast": rev["ast"]})
                    assert result["sha256"] == rev["sha256"]
                    print(
                        case["id"],
                        rev["sha256"],
                        len(rev["goldens"]),
                        "golden scenarios",
                    )
                print(
                    "Live Uvicorn health, catalog, create, get and model round trip passed."
                )
            finally:
                child.terminate()
                child.wait(timeout=5)


if __name__ == "__main__":
    main()
