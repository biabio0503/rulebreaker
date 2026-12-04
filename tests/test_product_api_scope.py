"""The offline application exposes analysis and can reopen historical patch records."""

from fastapi.testclient import TestClient
from job_client import wait_job
from rulebreak.api.main import app, create_app, create_legacy_app

URL = "http://127.0.0.1:8000"
API = "/api/v1"


def test_default_factory_and_asgi_entry_point_expose_the_same_product(tmp_path):
    current = create_app(tmp_path / "product.db")
    public = current.openapi()["paths"]
    assert public == app.openapi()["paths"]
    archived = create_legacy_app().openapi()["paths"]
    retired = {
        "/draft",
        "/interpretations/compare",
        "/board/repair",
        "/semantic/repair",
        "/runs/patch",
        "/runs/verify",
        "/patches/{fingerprint}/apply",
    }
    assert set(archived) - set(public) == {API + path for path in retired}
    with TestClient(current, base_url=URL) as client:
        for path in retired:
            result = client.post(
                API + path.replace("{fingerprint}", "example"), json={}
            )
            assert result.status_code in {404, 405}
        for path in (
            "/validate",
            "/simulate",
            "/board/analyze",
            "/semantic/analyze",
            "/semantic/replay",
        ):
            assert "post" in public[API + path]


def test_reopen_an_applied_revision_and_its_reports_in_the_product(tmp_path):
    database = tmp_path / "existing-project.db"
    with TestClient(create_legacy_app(database), base_url=URL) as old:
        project = old.post(
            API + "/projects",
            json={"name": "Saved history", "example_id": "club-attendance"},
        ).json()
        base = project["head_id"]
        hunt = wait_job(old, old.post(API + "/runs/hunt", json={"revision_id": base}))
        patch = wait_job(
            old,
            old.post(
                API + "/runs/patch", json={"revision_id": base, "hunt_id": hunt["id"]}
            ),
        )
        fingerprint = patch["result"]["frontier"][0]
        proof = wait_job(
            old,
            old.post(
                API + "/runs/verify",
                json={
                    "revision_id": base,
                    "patch_run_id": patch["id"],
                    "candidate_hash": fingerprint,
                },
            ),
        )
        saved = old.post(
            API + f"/patches/{fingerprint}/apply",
            json={"parent_id": base, "verification_id": proof["id"]},
        ).json()
        paths = [
            f"/revisions/{saved['id']}",
            f"/projects/{project['id']}/revisions",
            f"/runs/{patch['id']}/patch-evidence",
            f"/runs/{proof['id']}/verify-evidence",
            f"/runs/{proof['id']}/report",
            f"/runs/{proof['id']}/report?format=md",
        ]
        expected = [old.get(API + path).content for path in paths]
    with TestClient(create_app(database), base_url=URL) as product:
        for path, value in zip(paths, expected, strict=True):
            response = product.get(API + path)
            assert response.status_code == 200 and response.content == value
        analyzed = product.post(
            API + "/semantic/analyze",
            json={"source": saved["source"], "contract": {"mode": "rules"}},
        )
        assert (
            analyzed.status_code == 200
            and analyzed.json()["candidate_hash"] == fingerprint
        )


def test_loading_product_api_does_not_load_retired_product_engines():
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; from rulebreak.api.main import app; app.openapi(); "
                "print(sorted(m for m in sys.modules "
                "if m.startswith(('rulebreak.patch', 'rulebreak.drafts'))))"
            ),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "[]"
