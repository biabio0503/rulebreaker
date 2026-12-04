"""Black-box acceptance contracts for project and immutable revision storage."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app

API = "/api/v1"


@pytest.fixture()
def client(tmp_path: Path):
    with TestClient(
        create_app(tmp_path / "data.sqlite3"), base_url="http://127.0.0.1:8000"
    ) as session:
        yield session


def test_examples_and_persistent_clone(tmp_path: Path) -> None:
    db = tmp_path / "state.sqlite3"
    url = "http://127.0.0.1:8000"
    with TestClient(create_app(db), base_url=url) as c:
        assert c.get(f"{API}/health").json()["status"] == "ok"
        cases = c.get(f"{API}/examples").json()
        assert {s["id"] for s in cases} == {
            "connect-four-endgame",
            "club-attendance",
            "quest-receipt",
            "volunteer-points",
        }
        project = c.post(
            f"{API}/projects", json={"name": "동아리", "example_id": "club-attendance"}
        )
        assert project.status_code == 201
        p = project.json()
        v1 = c.get(f"{API}/revisions/{p['head_id']}").json()
        assert v1["project_id"] == p["id"] and v1["parent_id"] is None
        assert v1["goldens"] and v1["ast"]["id"] == "club-attendance"
        result = c.post(f"{API}/validate", json={"source": v1["source"]})
        assert result.json()["sha256"] == v1["sha256"]
        new = c.post(
            f"{API}/projects", json={"name": "Copy", "clone_revision_id": v1["id"]}
        ).json()
        copied = c.get(f"{API}/revisions/{new['head_id']}").json()
        assert copied["goldens"] == v1["goldens"]
        assert copied["source"] == v1["source"]
        assert copied["sha256"] == v1["sha256"]
        assert copied["id"] != v1["id"] and copied["project_id"] != v1["project_id"]
    with TestClient(create_app(db), base_url=url) as c:
        assert c.get(f"{API}/revisions/{v1['id']}").json() == v1
        assert c.get(f"{API}/projects/{p['id']}").json() == p
        assert len(c.get(f"{API}/projects").json()) == 2


def test_save_restore_and_invalid_draft(client: TestClient) -> None:
    c = client
    p = c.post(
        f"{API}/projects", json={"name": "Club", "example_id": "club-attendance"}
    ).json()
    v1 = c.get(f"{API}/revisions/{p['head_id']}").json()
    path = f"{API}/projects/{p['id']}/revisions"
    error = c.post(path, json={"source": "schema_version: [", "parent_id": v1["id"]})
    assert error.status_code == 400
    assert error.json()["details"]["line"] >= 1
    assert error.json()["request_id"] and isinstance(error.json()["path"], list)
    assert c.get(f"{API}/projects/{p['id']}").json()["head_id"] == v1["id"]
    changed_source = v1["source"].replace("club-attendance", "edited-model")
    new = c.post(path, json={"source": changed_source, "parent_id": v1["id"]})
    assert new.status_code == 201, new.text
    v2 = new.json()
    assert v2["parent_id"] == v1["id"] and v2["sha256"] != v1["sha256"]
    assert v2["goldens"] == v1["goldens"]
    restore_url = f"{API}/revisions/{v1['id']}/restore"
    assert c.post(restore_url, json={"parent_id": v1["id"]}).status_code == 409
    restored = c.post(restore_url, json={"parent_id": v2["id"]}).json()
    assert restored["parent_id"] == v2["id"] and restored["sha256"] == v1["sha256"]
    assert restored["goldens"] == v1["goldens"] and restored["source"] == v1["source"]
    assert restored["provenance"]["restored_from"] == v1["id"]
    assert [v["id"] for v in c.get(path).json()] == [restored["id"], v2["id"], v1["id"]]
    assert c.get(f"{API}/revisions/{v1['id']}").json() == v1


def test_concurrent_save_and_foreign_parent(client: TestClient) -> None:
    c = client
    one = c.post(
        f"{API}/projects", json={"name": "One", "example_id": "quest-receipt"}
    ).json()
    two = c.post(f"{API}/projects", json={"name": "Two"}).json()
    v1 = c.get(f"{API}/revisions/{one['head_id']}").json()
    data = {"source": v1["source"], "parent_id": v1["id"]}
    assert c.post(f"{API}/projects/{two['id']}/revisions", json=data).status_code == 409
    endpoint = f"{API}/projects/{one['id']}/revisions"

    def save(tag: str) -> int:
        return c.post(
            endpoint, json=data | {"source": data["source"] + "\n# " + tag}
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(save, ("a", "b"))) == [201, 409]
    revisions = c.get(endpoint).json()
    assert len(revisions) == 2 and revisions[0]["sha256"] == v1["sha256"]


def test_invalid_create_is_atomic(client: TestClient) -> None:
    c = client
    for data, status in [
        ({"name": "  "}, 422),
        ({"name": "Missing", "example_id": "missing"}, 404),
        ({"name": "Missing", "clone_revision_id": "unknown"}, 404),
        ({"name": "Invalid", "source": "invalid"}, 400),
        ({"name": "Both", "example_id": "club-attendance", "source": "other"}, 422),
    ]:
        assert c.post(f"{API}/projects", json=data).status_code == status
    assert c.get(f"{API}/projects").json() == []


def test_origin_host_and_payload_limits(client: TestClient) -> None:
    c = client
    url = f"{API}/validate"
    result = c.post(
        url, json={"source": "bad"}, headers={"Origin": "https://untrusted.invalid"}
    )
    assert result.status_code == 403
    assert (
        c.get(f"{API}/health", headers={"Host": "untrusted.invalid"}).status_code == 403
    )
    preflight = c.options(
        url,
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    response = c.post(url, json={"source": "#" * (256 * 1024 + 1)})
    assert response.status_code == 413
    assert len(response.text) < 2000
    payload = (b" " * 65536 for _ in range(33))
    streamed = c.post(
        url, content=payload, headers={"Content-Type": "application/json"}
    )
    assert streamed.status_code == 413 and len(streamed.text) < 2000
    malformed = c.post(
        url, content=b'{"source":', headers={"Content-Type": "application/json"}
    )
    assert malformed.status_code == 422 and malformed.json()["request_id"]
    assert c.get(f"{API}/projects").json() == []


def test_form_render_and_first_save(client: TestClient) -> None:
    c = client
    fixture = c.post(
        f"{API}/projects", json={"name": "Reference", "example_id": "volunteer-points"}
    ).json()
    source = c.get(f"{API}/revisions/{fixture['head_id']}").json()
    rendered = c.post(f"{API}/render-model", json={"ast": source["ast"]})
    assert rendered.status_code == 200 and rendered.json()["sha256"] == source["sha256"]
    assert rendered.json()["spans"] and rendered.json()["source"]
    blank = c.post(f"{API}/projects", json={"name": "Blank"}).json()
    first = c.post(
        f"{API}/projects/{blank['id']}/revisions",
        json={"parent_id": None, "source": source["source"]},
    )
    assert first.status_code == 201 and first.json()["goldens"] == []
    duplicates = source["goldens"][:1] * 2
    bad = c.post(
        f"{API}/projects/{blank['id']}/revisions",
        json={
            "parent_id": first.json()["id"],
            "source": source["source"],
            "goldens": duplicates,
        },
    )
    assert bad.status_code == 422
    assert (
        c.get(f"{API}/projects/{blank['id']}").json()["head_id"] == first.json()["id"]
    )


def test_readonly_storage_is_actionable_and_existing_project_survives(
    client, monkeypatch
):
    import sqlite3

    c = client
    project = c.post(f"{API}/projects", json={"name": "existing"}).json()
    connect = sqlite3.connect

    def readonly(*args, **kwargs):
        db = connect(*args, **kwargs)
        db.execute("PRAGMA query_only=ON")
        return db

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", readonly)
        failed = c.post(f"{API}/projects", json={"name": "new"})
        assert failed.status_code == 503
        assert failed.json()["code"] == "STORAGE_READONLY"
        assert "권한" in failed.json()["message"]
    assert [row["id"] for row in c.get(f"{API}/projects").json()] == [project["id"]]
