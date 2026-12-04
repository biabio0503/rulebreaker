"""Only the anonymous input text enters the real offline ASGI draft endpoint."""

import json
import sys
from pathlib import Path


def fence(root):
    approved = (root, Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve())

    def audit(event, args):
        if (
            event in {"open", "os.listdir", "os.scandir"}
            and args
            and isinstance(args[0], (str, bytes))
        ):
            p = Path(args[0]).resolve()
            if not any(p.is_relative_to(r) for r in approved):
                raise PermissionError("Draft worker filesystem boundary")
        if event in {"socket.connect", "subprocess.Popen", "os.system"}:
            raise PermissionError("Draft worker offline boundary")

    sys.addaudithook(audit)


if __name__ == "__main__":
    backend = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(backend))
    fence(backend)
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from rulebreak.api.drafts import router
    from rulebreak.dsl.compiler import CompileError, compile_model

    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/draft", json={"text": sys.stdin.read(), "provider": "template"}
        )
        body = response.json()
        result = {"http": response.status_code, "response": body}
        if isinstance(body, dict) and body.get("candidates"):
            verdicts = []
            for candidate in body["candidates"]:
                try:
                    model = compile_model(candidate["source"])
                    verdicts.append({"ok": True, "digest": model.digest})
                except CompileError as error:
                    verdicts.append({"ok": False, "code": error.code})
            result["compiled"] = verdicts
        print(json.dumps(result, ensure_ascii=False))
