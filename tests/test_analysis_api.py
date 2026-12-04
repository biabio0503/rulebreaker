"""Exercise the HTTP contract and persisted results of actual spawned analyses."""

import time

import pytest
from fastapi.testclient import TestClient

from rulebreak.api.main import create_app


@pytest.fixture
def lab(tmp_path):
    with TestClient(
        create_app(tmp_path / "lab.db"), base_url="http://127.0.0.1:8000"
    ) as client:
        project = client.post(
            "/api/v1/projects", json={"name": "출석", "example_id": "club-attendance"}
        ).json()
        yield client, project


def wait_job(client, submitted):
    assert submitted.status_code == 202, submitted.text
    job = submitted.json()
    deadline = time.monotonic() + 15
    while job["status"] in {"QUEUED", "RUNNING"}:
        assert time.monotonic() < deadline
        time.sleep(0.02)
        job = client.get(f"/api/v1/runs/{job['id']}").json()
    return job


def test_serialized_golden_and_persisted_hunt(lab):
    client, project = lab
    revision = project["head_id"]
    sim = client.post(
        "/api/v1/simulate",
        json={
            "revision_id": revision,
            "moves": [
                {"actor": "member", "action": a} for a in ("attend", "join", "attend")
            ],
        },
    )
    assert sim.status_code == 200, sim.text
    result = sim.json()
    assert [s["allowed"] for s in result["steps"]] == [False, True, True]
    assert result["final"]["member"]["reward"] == 30
    body = {"revision_id": revision, "bounds": {"depth": 8}}
    job = wait_job(client, client.post("/api/v1/runs/hunt", json=body))
    assert job["status"] == "COMPLETE"
    assert job["result"]["pairs"][0]["gap"] == 40
    assert job["result"]["revision_hash"] == result["revision_hash"]
    repeated = wait_job(client, client.post("/api/v1/runs/hunt", json=body))
    assert repeated["result_sha256"] == job["result_sha256"]
    partial = wait_job(
        client,
        client.post(
            "/api/v1/runs/hunt",
            json={"revision_id": revision, "bounds": {"max_states": 1}},
        ),
    )
    assert partial["status"] == "PARTIAL" and partial["cutoff"] == "STATE_LIMIT"


def test_saved_pair_graph_and_failure_response(lab):
    client, project = lab
    revision = project["head_id"]
    job = wait_job(
        client, client.post("/api/v1/runs/hunt", json={"revision_id": revision})
    )
    url = "/api/v1/runs/" + job["id"] + "/pairs/"
    proof = client.get(url + "0")
    assert proof.status_code == 200, proof.text
    data = proof.json()
    assert data["one_minimal"] and sum(x["delta"] for x in data["blame"]) == 40
    assert data["minimal"]["alternative"]["final"]["member"]["reward"] == 70
    assert client.get(url + "8").status_code == 404
    graph = client.get(f"/api/v1/revisions/{revision}/graph").json()
    assert any(n["id"] == "attend.effects.1" and n["line"] > 0 for n in graph["nodes"])
    assert graph["cycles"] and not graph["truncated"]


def test_patch_results_from_same_revision_only(lab):
    client, project = lab
    base = project["head_id"]
    hunt = wait_job(
        client, client.post("/api/v1/runs/hunt", json={"revision_id": base})
    )
    assert client.get(f"/api/v1/runs/{hunt['id']}/hunt-evidence").status_code == 200
    job = wait_job(
        client,
        client.post(
            "/api/v1/runs/patch", json={"revision_id": base, "hunt_id": hunt["id"]}
        ),
    )
    assert job["status"] == "COMPLETE", job
    evidence = client.get(f"/api/v1/runs/{job['id']}/patch-evidence")
    assert evidence.status_code == 200, evidence.text
    data = evidence.json()
    assert len(data["frontier"]) == 1
    row = next(c for c in data["candidates"] if c["sha256"] in data["frontier"])
    assert (row["residual_gap"], row["failed_goldens"], row["reward_loss"]) == (0, 0, 0)
    assert (
        client.post(
            "/api/v1/runs/patch",
            json={"revision_id": "different", "hunt_id": hunt["id"]},
        ).status_code
        == 409
    )
    assert client.get(f"/api/v1/projects/{project['id']}").json()["head_id"] == base


def test_verified_patch_explicit_apply_and_restore(lab):
    client, project = lab
    base = project["head_id"]
    hunt = wait_job(
        client, client.post("/api/v1/runs/hunt", json={"revision_id": base})
    )
    patch = wait_job(
        client,
        client.post(
            "/api/v1/runs/patch", json={"revision_id": base, "hunt_id": hunt["id"]}
        ),
    )
    fingerprint = patch["result"]["frontier"][0]
    for row in patch["result"]["candidates"]:
        request = {
            "revision_id": base,
            "patch_run_id": patch["id"],
            "candidate_hash": row["sha256"],
        }
        run = wait_job(client, client.post("/api/v1/runs/verify", json=request))
        assert run["status"] == "COMPLETE", run
        evidence = client.get(f"/api/v1/runs/{run['id']}/verify-evidence")
        assert evidence.status_code == 200, evidence.text
        apply = f"/api/v1/patches/{row['sha256']}/apply"
        data = {"parent_id": base, "verification_id": run["id"]}
        if row["sha256"] == fingerprint:
            assert evidence.json()["verdict"] == "PASS"
            chosen = (apply, data)
        else:
            assert evidence.json()["verdict"] == "FAIL"
            assert client.post(apply, json=data).status_code == 409
    applied = client.post(chosen[0], json=chosen[1])
    assert applied.status_code == 201, applied.text
    assert (
        applied.json()["sha256"] == fingerprint and applied.json()["parent_id"] == base
    )
    assert client.post(chosen[0], json=chosen[1]).status_code == 409
    restored = client.post(
        f"/api/v1/revisions/{base}/restore", json={"parent_id": applied.json()["id"]}
    ).json()
    assert (
        restored["id"] != base and restored["sha256"] == hunt["result"]["revision_hash"]
    )
