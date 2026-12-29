import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "test.db"))
    return TestClient(app, base_url="http://127.0.0.1")


def test_contradiction_needs_replace(client):
    fact = {"category": "education", "name": "degree", "value": "A"}
    assert client.put("/facts", json=fact).status_code == 200
    fact["value"] = "B"
    assert client.put("/facts", json=fact).status_code == 409
    assert client.put("/facts", json={**fact, "replace": True}).status_code == 200
    assert [f["value"] for f in client.get("/facts").json()] == ["B"]


def test_duplicate_job(client):
    job = {"company": "Acme", "title": "IT Intern"}
    assert client.post("/jobs", json=job).status_code == 201
    assert client.post("/jobs", json={**job, "title": "it  intern"}).status_code == 409


def test_approval_required_and_stats(client):
    job_id = client.post("/jobs", json={"company": "Acme", "title": "Dev"}).json()["id"]
    app_id = client.post("/applications", json={"job_id": job_id}).json()["id"]
    url = f"/applications/{app_id}/status"
    assert client.post(url, json={"status": "submitted"}).status_code == 409
    for status in ("approved", "submitted", "interview"):
        assert client.post(url, json={"status": status}).status_code == 200
    s = client.get("/stats").json()
    assert (s["submitted"], s["remaining"], s["interview_rate"]) == (1, 99, 1.0)


def test_unknown_job(client):
    assert client.post("/applications", json={"job_id": 999}).status_code == 409
