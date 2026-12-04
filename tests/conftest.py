"""Isolated backend for local HTTP integration tests."""

import pytest
from fastapi.testclient import TestClient
from rulebreak.api.main import create_app, create_legacy_app


def studio(app):
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        project = client.post(
            "/api/v1/projects", json={"name": "출석", "example_id": "club-attendance"}
        ).json()
        yield client, project


@pytest.fixture
def lab(tmp_path):
    yield from studio(create_app(tmp_path / "lab.db"))


@pytest.fixture
def legacy_lab(tmp_path):
    yield from studio(create_legacy_app(tmp_path / "lab.db"))
