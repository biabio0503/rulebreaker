"""Download linked analysis evidence from immutable local records."""

from typing import Literal

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from rulebreak.report.contract import RunReport
from rulebreak.report.export import assemble, linked_run, markdown
from rulebreak.storage.store import Store
from rulebreak.worker.manager import ENGINE_VERSION

router = APIRouter(prefix="/api/v1")


@router.get(
    "/runs/{ident}/report",
    response_model=RunReport,
    responses={200: {"content": {"text/markdown": {}}}},
)
def report(
    ident: str, request: Request, format: Literal["json", "md"] = "json"
) -> Response:
    repo: Store = request.app.state.store
    job = repo.get_job(ident)
    rev = repo.get_revision(job.revision_id)
    payload = job.result or {}
    related = []
    for key in ("hunt_id", "patch_run_id"):
        if key in payload:
            parent = repo.get_job(payload[key])
            if parent.revision_id == rev.id:
                related.append(linked_run(parent.model_dump()))
    record = assemble(rev.project_id, rev.sha256, job.model_dump(), related)
    if job.engine_version != ENGINE_VERSION:
        record.limitations.append(
            "이 기록은 이전 엔진에서 생성했습니다. 현재 버전으로 다시 검증해야 패치를 적용할 수 있습니다."
        )
    headers = {
        "Content-Disposition": f'attachment; filename="rulebreak-{job.id}.{format}"'
    }
    if format == "md":
        return Response(markdown(record), media_type="text/markdown", headers=headers)
    return JSONResponse(record.model_dump(mode="json"), headers=headers)
