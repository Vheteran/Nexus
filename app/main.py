import sqlite3
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .db import connect


app = FastAPI(title="NEXUS", version="0.1.0")

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost"]
)


# Allowed status changes.
# 'submitted' is only reachable after 'approved'.
NEXT = {
    "draft": {"approved", "withdrawn"},
    "approved": {"submitted", "draft", "withdrawn"},
    "submitted": {"interview", "rejected", "offer", "withdrawn"},
    "interview": {"interview", "rejected", "offer", "withdrawn"},
    "offer": {"withdrawn"},
    "rejected": set(),
    "withdrawn": set(),
}


class Base(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Fact(Base):
    category: str = Field(min_length=1)
    name: str = Field(min_length=1)
    value: str = Field(min_length=1)
    status: Literal["confirmed", "claimed", "unverified"] = "claimed"
    replace: bool = False


class Job(Base):
    company: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    location: str = Field(default="", max_length=200)
    platform: str = Field(default="", max_length=100)
    url: str = Field(default="", max_length=2048)
    description: str = ""
    source_id: str = Field(default="", max_length=255)
    published_at: str = Field(default="", max_length=100)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value):
        if not value:
            return value

        if any(char.isspace() or ord(char) < 32 for char in value):
            raise ValueError(
                "URL must not contain whitespace or control characters."
            )

        try:
            parsed = urlsplit(value)

            if parsed.scheme.lower() not in ("http", "https"):
                raise ValueError("URL must use HTTP or HTTPS.")

            if not parsed.netloc or not parsed.hostname:
                raise ValueError("URL must contain a valid hostname.")

            if parsed.username is not None or parsed.password is not None:
                raise ValueError("URL must not contain login credentials.")

            # Accessing port checks whether it is valid.
            parsed.port

        except ValueError as err:
            raise ValueError(f"Invalid job URL: {err}")

        return value

    @field_validator("platform", "source_id")
    @classmethod
    def validate_source_fields(cls, value):
        if any(ord(char) < 32 for char in value):
            raise ValueError(
                "Source fields must not contain control characters."
            )

        return value


class NewApplication(Base):
    job_id: int
    cv_file: str = ""


class StatusChange(Base):
    status: Literal[
        "draft",
        "approved",
        "submitted",
        "interview",
        "offer",
        "rejected",
        "withdrawn"
    ]
    note: str = ""


def dedupe_key(job: Job) -> str:
    parts = (job.company, job.title, job.location)
    return "|".join(
        " ".join(part.lower().split())
        for part in parts
    )


@app.put("/facts")
def save_fact(fact: Fact):
    cat, name = fact.category.lower(), fact.name.lower()

    with connect() as db:
        old = db.execute(
            "SELECT value FROM facts WHERE category=? AND name=?",
            (cat, name)
        ).fetchone()

        if old and old["value"] != fact.value and not fact.replace:
            raise HTTPException(
                409,
                f"Contradiction: stored value is '{old['value']}'. "
                "Send replace=true to overwrite it."
            )

        db.execute(
            "INSERT INTO facts (category,name,value,status) "
            "VALUES (?,?,?,?) "
            "ON CONFLICT(category,name) DO UPDATE SET "
            "value=excluded.value, "
            "status=excluded.status, "
            "updated_at=CURRENT_TIMESTAMP",
            (cat, name, fact.value, fact.status)
        )

    return {"saved": True}


@app.get("/facts")
def list_facts():
    with connect() as db:
        return [
            dict(row)
            for row in db.execute(
                "SELECT * FROM facts ORDER BY category,name"
            )
        ]


@app.post("/jobs", status_code=201)
def add_job(job: Job):
    try:
        with connect() as db:
            cur = db.execute(
                "INSERT INTO jobs "
                "(company,title,location,platform,url,description,"
                "dedupe_key,source_id,published_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    job.company,
                    job.title,
                    job.location,
                    job.platform,
                    job.url,
                    job.description,
                    dedupe_key(job),
                    job.source_id,
                    job.published_at
                )
            )

            return {"id": cur.lastrowid}

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Duplicate vacancy")


@app.get("/jobs")
def list_jobs():
    with connect() as db:
        return [
            dict(row)
            for row in db.execute(
                "SELECT * FROM jobs ORDER BY id DESC"
            )
        ]


@app.post("/applications", status_code=201)
def create_application(new: NewApplication):
    try:
        with connect() as db:
            cur = db.execute(
                "INSERT INTO applications (job_id,cv_file) VALUES (?,?)",
                (new.job_id, new.cv_file)
            )

            db.execute(
                "INSERT INTO events (application_id,status) "
                "VALUES (?,'draft')",
                (cur.lastrowid,)
            )

            return {"id": cur.lastrowid}

    except sqlite3.IntegrityError:
        raise HTTPException(
            409,
            "Unknown job, or you already have an application for it"
        )


@app.post("/applications/{app_id}/status")
def change_status(app_id: int, change: StatusChange):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")

        row = db.execute(
            "SELECT status FROM applications WHERE id=?",
            (app_id,)
        ).fetchone()

        if not row:
            raise HTTPException(404, "No such application")

        if change.status not in NEXT[row["status"]]:
            raise HTTPException(
                409,
                f"Cannot go from {row['status']} to {change.status}"
            )

        db.execute(
            "UPDATE applications SET status=?, "
            "submitted_at=CASE WHEN ?='submitted' "
            "THEN CURRENT_TIMESTAMP ELSE submitted_at END "
            "WHERE id=?",
            (change.status, change.status, app_id)
        )

        db.execute(
            "INSERT INTO events (application_id,status,note) "
            "VALUES (?,?,?)",
            (app_id, change.status, change.note)
        )

    return {"status": change.status}


@app.get("/applications")
def list_applications():
    with connect() as db:
        return [
            dict(row)
            for row in db.execute(
                "SELECT a.*, j.company, j.title "
                "FROM applications a "
                "JOIN jobs j ON j.id=a.job_id "
                "ORDER BY a.id DESC"
            )
        ]


@app.get("/stats")
def stats():
    with connect() as db:

        def count(sql):
            return db.execute(sql).fetchone()[0]

        sent = count(
            "SELECT COUNT(*) FROM applications "
            "WHERE submitted_at IS NOT NULL"
        )

        week = count(
            "SELECT COUNT(*) FROM applications "
            "WHERE submitted_at >= datetime('now','-7 days')"
        )

        interviews = count(
            "SELECT COUNT(DISTINCT application_id) "
            "FROM events WHERE status='interview'"
        )

        waiting = count(
            "SELECT COUNT(*) FROM applications "
            "WHERE status='submitted'"
        )

    return {
        "submitted": sent,
        "last_7_days": week,
        "awaiting_response": waiting,
        "interview_rate": round(interviews / sent, 2) if sent else 0,
        "target": 100,
        "remaining": max(100 - sent, 0)
    }


# Register application routers.

from .match import router as match_router  # noqa: E402

app.include_router(match_router)

from .cv import router as cv_router  # noqa: E402
from .discover import router as discover_router  # noqa: E402

app.include_router(cv_router)
app.include_router(discover_router)

from .screening import router as screening_router

app.include_router(screening_router)