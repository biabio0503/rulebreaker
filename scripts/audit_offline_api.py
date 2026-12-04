"""Exercise an installed RuleBreak over loopback with external Python sockets denied."""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener


@contextmanager
def serving(database):
    import uvicorn
    from rulebreak.api.main import create_app

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        config = uvicorn.Config(create_app(database), log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]})
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("The local API failed to start")
                time.sleep(0.01)
            yield f"http://127.0.0.1:{listener.getsockname()[1]}/api/v1"
        finally:
            server.should_exit = True
            thread.join(10)
            if thread.is_alive():
                raise RuntimeError("The local API failed to stop")


def main():
    external = []
    local = []

    def restrict(event, args):
        if event == "socket.getaddrinfo":
            host = args[0]
        elif event == "socket.connect" and isinstance(args[1], tuple):
            host = args[1][0]
        else:
            return
        if host not in {"127.0.0.1", "::1", "localhost"}:
            external.append(host)
            raise PermissionError("External network disabled during offline audit")
        local.append(event)

    sys.addaudithook(restrict)
    opener = build_opener(ProxyHandler({}))

    def request(api, route, data=None):
        body = None if data is None else json.dumps(data).encode()
        req = Request(
            api + route, data=body, headers={"Content-Type": "application/json"}
        )
        with opener.open(req, timeout=15) as response:
            return json.load(response)

    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory) / "audit.sqlite3"
        with serving(db) as api:
            assert request(api, "/health") == {"status": "ok"}
            project = request(
                api,
                "/projects",
                {"name": "Offline game", "example_id": "connect-four-endgame"},
            )
            revision = request(api, "/revisions/" + project["head_id"])
            data = {"source": revision["source"], "contract": {"mode": "rules"}}
            packet = request(api, "/semantic/result?include_violation_step=true", data)
            finding = packet["analysis"]["findings"][0]
            assert (
                finding["actor"] == "gold"
                and packet["finding_details"][0]["violation_step"] == 1
            )
        with serving(db) as api:
            assert (
                request(api, "/projects/" + project["id"])["head_id"] == revision["id"]
            )
            trace = request(
                api,
                "/simulate",
                {"revision_id": revision["id"], "moves": finding["moves"]},
            )
            assert (
                trace["steps"][0]["allowed"]
                and trace["steps"][0]["before"] != trace["steps"][0]["after"]
            )
            receipt = {k: finding[k] for k in ("kind", "property_id", "actor", "moves")}
            receipt["sha256"] = packet["finding_details"][0]["evidence_sha256"]
            assert request(
                api,
                "/semantic/replay",
                {**data, "candidate_hash": revision["sha256"], "receipt": receipt},
            ) == {"matched": True}
    assert not external and local
    print(
        json.dumps(
            {
                "reopened_revision": True,
                "replayed_receipt": True,
                "local_socket_events": len(local),
                "external_attempts": external,
            }
        )
    )


if __name__ == "__main__":
    main()
