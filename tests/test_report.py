"""A download must preserve provenance, scope and missing evidence across formats."""

from job_client import wait_job


def test_report_has_reproducible_numbers_without_private_source(lab):
    client, project = lab
    revision = project["head_id"]
    run = wait_job(
        client, client.post("/api/v1/runs/hunt", json={"revision_id": revision})
    )
    path = f"/api/v1/runs/{run['id']}/report"
    export = client.get(path, params={"format": "json"})
    assert export.status_code == 200, export.text
    report = export.json()
    assert report["schema_version"] == 1
    assert report["revision_hash"] == run["result"]["revision_hash"]
    assert (
        report["run_id"] == run["id"] and report["result_hash"] == run["result_sha256"]
    )
    assert report["summary"]["max_gap"] == 40 and report["summary"]["pair_count"] == 4
    assert report["bounds"] == run["bounds"] and report["runtime_ms"] >= 0
    assert "source" not in report["summary"]
    markdown = client.get(path, params={"format": "md"})
    assert markdown.status_code == 200 and markdown.headers["content-type"].startswith(
        "text/markdown"
    )
    assert report["revision_hash"] in markdown.text and "40" in markdown.text


def test_partial_report_retains_cutoff_and_no_claim_of_zero(lab):
    client, project = lab
    run = wait_job(
        client,
        client.post(
            "/api/v1/runs/hunt",
            json={"revision_id": project["head_id"], "bounds": {"max_states": 1}},
        ),
    )
    report = client.get(f"/api/v1/runs/{run['id']}/report").json()
    assert report["status"] == "PARTIAL" and report["cutoff"] == "STATE_LIMIT"
    assert report["summary"]["max_gap"] is None
    assert report["limitations"]


def test_verification_report_connects_before_candidates_and_after(legacy_lab):
    client, project = legacy_lab
    base = project["head_id"]

    def run(kind, body):
        return wait_job(
            client,
            client.post(f"/api/v1/runs/{kind}", json={"revision_id": base, **body}),
        )

    hunt = run("hunt", {})
    patches = run("patch", {"hunt_id": hunt["id"]})
    candidate = patches["result"]["frontier"][0]
    proof = run("verify", {"patch_run_id": patches["id"], "candidate_hash": candidate})
    url = f"/api/v1/runs/{proof['id']}/report"
    data = client.get(url).json()
    assert data["summary"]["verdict"] == "PASS" and data["summary"]["max_gap"] == 0
    assert data["summary"]["golden_passes"] == data["summary"]["golden_total"] == 5
    assert data["summary"]["checked_old_pairs"] == 4
    assert [r["run_id"] for r in data["related"]] == [hunt["id"], patches["id"]]
    assert data["related"][1]["summary"]["edit_budget"] == 4
    assert len(data["related"][1]["summary"]["candidates"]) == 3
    assert data["related"][0]["summary"]["max_gap"] == 40
    assert "PASS" in client.get(url, params={"format": "md"}).text
    assert client.get(url, params={"format": "bad"}).status_code == 422
