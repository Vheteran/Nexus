from fastapi.testclient import TestClient

from app.main import app
from app import discover as discover_module


def test_discover_rejects_bad_records_and_keeps_valid_jobs(
    tmp_path,
    monkeypatch
):
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "test.db"))

    fake_jobs = [
        None,
        {
            "company": "Acme",
            "title": "Invalid URL Job",
            "url": "javascript:alert(1)",
        },
        {
            "company": "Tech Company",
            "title": "Python Developer",
            "description": None,
            "url": "https://example.com/jobs/123",
        },
    ]

    monkeypatch.setattr(
        discover_module,
        "fetch_jobicy",
        lambda **kwargs: fake_jobs
    )

    monkeypatch.setattr(
        discover_module,
        "fetch_himalayas",
        lambda **kwargs: []
    )

    client = TestClient(app, base_url="http://127.0.0.1")

    response = client.post(
        "/discover",
        params={"what": "python"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_added"] == 1
    assert len(data["rejected"]) == 2

    assert data["added"][0]["title"] == "Python Developer"
    assert data["added"][0]["company"] == "Tech Company"


def test_discover_handles_invalid_provider_response(
    tmp_path,
    monkeypatch
):
    monkeypatch.setenv("NEXUS_DB", str(tmp_path / "test.db"))

    monkeypatch.setattr(
        discover_module,
        "fetch_jobicy",
        lambda **kwargs: {"unexpected": "response"}
    )

    monkeypatch.setattr(
        discover_module,
        "fetch_himalayas",
        lambda **kwargs: [
            {
                "company": "Acme",
                "title": "Backend Developer",
                "url": "https://example.com/jobs/456",
            }
        ]
    )

    client = TestClient(app, base_url="http://127.0.0.1")

    response = client.post(
        "/discover",
        params={"what": "python"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_added"] == 1
    assert data["added"][0]["title"] == "Backend Developer"
    assert len(data["source_errors"]) == 1
    assert data["source_errors"][0]["source"] == "Jobicy"