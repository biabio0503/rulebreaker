"""Process-isolation, cancellation, deadlines and persistence acceptance."""

import os
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app
from rulebreak.api.models import Error, Revision
from rulebreak.worker.manager import JobOutcome

API = "/api/v1"
URL = "http://127.0.0.1:8000"


def return_identity(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    return JobOutcome({"sha256": revision.sha256, "pid": os.getpid(), "input": payload})


def slow(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    time.sleep(8)
    return return_identity(revision, payload)


def fail(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    raise ValueError("private test-only detail that must not be returned")


def stop_without_result(revision: Revision, payload: dict[str, Any]) -> JobOutcome:
    os._exit(2)


def wait(c: TestClient, ident: str, statuses: set[str]) -> dict[str, Any]:
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        result = c.get(f"{API}/runs/{ident}").json()
        if result["status"] in statuses:
            return result
        time.sleep(0.02)
    pytest.fail(f"worker did not reach {statuses}")


def test_workers_success_capacity_cancel_and_time_limit(tmp_path: Path) -> None:
    app = create_app(tmp_path / "data.sqlite3", capacity=1)
    with TestClient(app, base_url=URL) as c:
        project = c.post(
            f"{API}/projects", json={"name": "Job", "example_id": "club-attendance"}
        ).json()
        revision_id = project["head_id"]
        jobs = app.state.jobs
        first = jobs.submit(
            "test", revision_id, {"depth": 8}, {"case": 42}, return_identity, 5
        )
        done = wait(c, first.id, {"COMPLETE"})
        assert done["result"]["pid"] != os.getpid()
        assert done["result"]["input"] == {"case": 42}
        assert (
            done["result"]["sha256"]
            == c.get(f"{API}/revisions/{revision_id}").json()["sha256"]
        )
        assert (
            done["started_at"]
            and done["finished_at"]
            and len(done["result_sha256"]) == 64
        )
        assert c.post(f"{API}/runs/{first.id}/cancel").json() == done
        # The child persists its result before exiting; await release of the process slot.
        release = time.monotonic() + 2
        while jobs.active and time.monotonic() < release:
            time.sleep(0.02)
        pending = jobs.submit("test", revision_id, {}, {}, slow, 10)
        wait(c, pending.id, {"RUNNING"})
        with pytest.raises(Error) as busy:
            jobs.submit("test", revision_id, {}, {}, slow, 10)
        assert busy.value.status == 429
        start = time.monotonic()
        stopped = c.post(f"{API}/runs/{pending.id}/cancel").json()
        assert stopped["status"] == "CANCELLED" and stopped["result"] is None
        assert pending.id not in jobs.active and time.monotonic() - start < 2
        short = jobs.submit("test", revision_id, {}, {}, slow, 0.25)
        partial = wait(c, short.id, {"PARTIAL"})
        assert partial["cutoff"] == "TIME_LIMIT" and partial["result"] is None
        records = c.get(f"{API}/projects/{project['id']}/runs").json()
        assert [r["id"] for r in records] == [short.id, pending.id, first.id]
    with TestClient(create_app(tmp_path / "data.sqlite3"), base_url=URL) as c:
        assert c.get(f"{API}/runs/{first.id}").json() == done


def test_worker_failure_crash_and_restart(tmp_path: Path) -> None:
    db = tmp_path / "data.sqlite3"
    app = create_app(db)
    with TestClient(app, base_url=URL) as c:
        p = c.post(
            f"{API}/projects", json={"name": "Failure", "example_id": "quest-receipt"}
        ).json()
        first = app.state.jobs.submit("test", p["head_id"], {}, {}, fail, 5)
        other = app.state.jobs.submit(
            "test", p["head_id"], {}, {}, stop_without_result, 5
        )
        assert wait(c, first.id, {"FAILED"})["cutoff"] == "WORKER_ERROR"
        assert "private test-only detail" not in c.get(f"{API}/runs/{first.id}").text
        assert wait(c, other.id, {"FAILED"})["cutoff"] == "WORKER_EXITED"
        orphan = app.state.store.new_job("test", p["head_id"], {}, 0, "test")
        assert app.state.store.start(orphan.id)
    with TestClient(create_app(db), base_url=URL) as c:
        record = c.get(f"{API}/runs/{orphan.id}").json()
        assert record["status"] == "FAILED" and record["cutoff"] == "SERVER_RESTART"
