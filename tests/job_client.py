"""Wait for an actually submitted worker and retain its terminal record."""

import time


def wait_job(client, submitted):
    assert submitted.status_code == 202, submitted.text
    job = submitted.json()
    deadline = time.monotonic() + 15
    while job["status"] in {"QUEUED", "RUNNING"}:
        assert time.monotonic() < deadline
        time.sleep(0.02)
        job = client.get(f"/api/v1/runs/{job['id']}").json()
    return job
