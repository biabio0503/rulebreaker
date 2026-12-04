"""Check real loopback HTTP against a synthetic Ollama-compatible protocol fixture."""

import asyncio
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import yaml
from rulebreak.drafts.local import suggest


def main() -> None:
    source = (
        Path(__file__).parents[1] / "examples/club-attendance/model.yaml"
    ).read_text()
    model = yaml.safe_load(source)
    seen: list[str] = []

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(self.path)
            if self.path == "/api/show":
                assert set(data) == {"model", "verbose"}
                response = {
                    "details": {"format": "gguf"},
                    "model_info": {"general.architecture": "fixture"},
                }
            elif self.path == "/api/generate":
                assert (
                    "PRIVATE_TEST_MARKER" not in data["prompt"]
                    and "attendance" in data["prompt"]
                )
                response = {"done": True, "response": json.dumps(model)}
            else:
                self.send_error(404)
                return
            body = json.dumps(response).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            os.environ["OLLAMA_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
            os.environ["RULEBREAK_OLLAMA_MODEL"] = "test-fixture"
            draft = asyncio.run(suggest("출석 PRIVATE_TEST_MARKER 에 13점 지급", True))
            assert seen == ["/api/show", "/api/generate"] and len(draft.candidates) == 1
            print(
                "Loopback transport passed; model metadata checked; source text omitted; suggested DSL compiled."
            )
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
