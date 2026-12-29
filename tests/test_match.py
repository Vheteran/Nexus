import json

from app import match
from test_api import client  # noqa: F401


def test_unsupported_claim_is_downgraded(client, monkeypatch):
    client.put("/facts", json={"category": "skill", "name": "python", "value": "Python"})
    job_id = client.post("/jobs", json={"company": "Acme", "title": "Dev"}).json()["id"]
    advert = "We need Python and also five years of Java experience.\nApply now."
    r = client.put(f"/jobs/{job_id}/description", content=advert,
                   headers={"Content-Type": "text/plain"})
    assert r.status_code == 200
    reply = {"requirements": [
        {"requirement": "Python", "required": True, "verdict": "meets", "fact_ids": [1]},
        {"requirement": "Java", "required": True, "verdict": "meets", "fact_ids": [99]}]}
    monkeypatch.setattr(match, "generate_text", lambda *a, **k: json.dumps(reply))
    out = client.post(f"/jobs/{job_id}/match").json()
    assert out["score"] == 50
    assert out["requirements"][1]["verdict"] == "missing information"
