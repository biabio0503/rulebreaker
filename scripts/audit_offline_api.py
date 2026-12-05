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
            contracts = (
                {"mode": "rules"},
                {
                    "mode": "intent",
                    "properties": [
                        {
                            "id": "wait_for_gold_turn",
                            "kind": "permission",
                            "source": "Gold may drop a disc only on its own turn.",
                            "action": "drop_gold",
                            "actor": "gold",
                            "when": "turn != 'gold'",
                            "expect": False,
                        }
                    ],
                },
            )
            replays = []
            for contract in contracts:
                data = {"source": revision["source"], "contract": contract}
                packet = request(
                    api, "/semantic/result?include_violation_step=true", data
                )
                expected = (
                    "turn_gold" if contract["mode"] == "rules" else "wait_for_gold_turn"
                )
                index, finding = next(
                    (i, witness)
                    for i, witness in enumerate(packet["analysis"]["findings"])
                    if witness["property_id"] == expected
                )
                detail = packet["finding_details"][index]
                assert finding["actor"] == "gold" and detail["violation_step"] == 1
                receipt = {
                    k: finding[k] for k in ("kind", "property_id", "actor", "moves")
                }
                receipt["sha256"] = detail["evidence_sha256"]
                replays.append(
                    {**data, "candidate_hash": revision["sha256"], "receipt": receipt}
                )
        with serving(db) as api:
            assert (
                request(api, "/projects/" + project["id"])["head_id"] == revision["id"]
            )
            for replay in replays:
                trace = request(
                    api,
                    "/simulate",
                    {
                        "revision_id": revision["id"],
                        "moves": replay["receipt"]["moves"],
                    },
                )
                assert (
                    trace["steps"][0]["allowed"]
                    and trace["steps"][0]["before"] != trace["steps"][0]["after"]
                )
                assert request(api, "/semantic/replay", replay) == {"matched": True}
    assert not external and local
    print(
        json.dumps(
            {
                "reopened_revision": True,
                "replayed_receipt": True,
                "replayed_modes": [r["contract"]["mode"] for r in replays],
                "local_socket_events": len(local),
                "external_attempts": external,
            }
        )
    )


if __name__ == "__main__":
    main()
