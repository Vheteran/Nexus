import io
import json

from docx import Document

from app import cv, discover
from test_api import client  # noqa: F401


def test_cv_proposals_are_not_saved(client, monkeypatch):
    doc, buf = Document(), io.BytesIO()
    doc.add_paragraph("Python programming")
    doc.save(buf)
    reply = {
        "facts": [
            {"category": "skill", "name": "a", "value": "Python programming"},
            {"category": "skill", "name": "b", "value": "Java"}
        ]
    }
    monkeypatch.setattr(cv, "generate_text", lambda *a, **k: json.dumps(reply))
    out = client.post("/cv/propose", files={"file": ("cv.docx", buf.getvalue())}).json()
    assert [f["found_in_cv"] for f in out["facts"]] == [True, False]
    assert client.get("/facts").json() == []


def test_discover_dedupes_and_flags(client, monkeypatch):
    good = {
        "title": "IT Intern",
        "company": "Acme",
        "description": "Help desk",
        "location": "South Africa",
        "platform": "Jobicy",
        "url": "https://example.com/job/1"
    }

    bad = {
        **good,
        "title": "Clerk",
        "description": "Pay a registration fee"
    }

    monkeypatch.setattr(discover, "fetch_jobicy", lambda **kwargs: [good, good, bad])
    monkeypatch.setattr(discover, "fetch_himalayas", lambda **kwargs: [good])

    out = client.post("/discover?what=intern").json()

    assert out["total_added"] == 1
    assert out["duplicates"] == 2
    assert len(out["suspicious"]) == 1
    assert out["source_errors"] == []

    assert client.get("/gaps").json() == []
