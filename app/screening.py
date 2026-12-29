import json
import re

from fastapi import APIRouter

from .db import connect

router = APIRouter()


def screen_job(job: dict) -> dict:
    title = (job.get("title") or "").lower()
    location = (job.get("location") or "").lower()
    reasons = []

    south_africa_terms = (
        "south africa",
        "south african",
        "south africa only",
    )

    worldwide_terms = (
        "worldwide",
        "work from anywhere",
        "anywhere in the world",
        "global remote",
    )

    restricted_terms = (
        "united states only",
        "us only",
        "usa only",
        "must be based in the united states",
        "uk only",
        "united kingdom only",
        "canada only",
        "australia only",
        "europe only",
    )

    if any(term in location for term in south_africa_terms):
        eligibility = "eligible"
        reasons.append("South Africa is listed as an eligible location.")

    elif any(term in location for term in worldwide_terms):
        eligibility = "eligible"
        reasons.append("Listing indicates worldwide remote work.")

    elif any(term in location for term in restricted_terms):
        eligibility = "ineligible"
        reasons.append("Location restriction excludes South Africa.")

    elif "remote" in location:
        eligibility = "needs_review"
        reasons.append("Remote location, but South African eligibility is unclear.")

    elif not location.strip():
        eligibility = "needs_review"
        reasons.append("No location information provided.")

    else:
        eligibility = "needs_review"
        reasons.append("Location needs manual verification.")

    if re.search(r"\bintern(ship)?\b", title):
        experience_level = "internship"
        reasons.append("Job title identifies an internship.")

    elif any(term in title for term in (
        "graduate", "new grad", "graduate programme", "graduate program"
    )):
        experience_level = "graduate"
        reasons.append("Job title identifies a graduate opportunity.")

    elif any(term in title for term in (
        "senior", "lead ", "principal", "head of", "director", "chief ", "manager"
    )):
        experience_level = "senior"
        reasons.append("Job title indicates a senior or leadership position.")

    elif any(term in title for term in (
        "junior", "entry level", "entry-level", "trainee", "associate"
    )):
        experience_level = "junior"
        reasons.append("Job title indicates an entry-level position.")

    elif any(term in title for term in (
        "mid-level", "mid level", "intermediate"
    )):
        experience_level = "mid_level"
        reasons.append("Job title indicates a mid-level position.")

    else:
        experience_level = "unknown"
        reasons.append("Experience level is unclear from the job title.")

    return {
        "eligibility": eligibility,
        "experience_level": experience_level,
        "reasons": reasons,
    }


@router.post("/screen")
def screen_all_jobs():
    screened = 0

    with connect() as db:
        jobs = db.execute("SELECT * FROM jobs").fetchall()

        for job in jobs:
            result = screen_job(dict(job))

            db.execute(
                """
                INSERT INTO screening_results
                    (job_id, eligibility, experience_level, reasons, screened_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(job_id) DO UPDATE SET
                    eligibility = excluded.eligibility,
                    experience_level = excluded.experience_level,
                    reasons = excluded.reasons,
                    screened_at = CURRENT_TIMESTAMP
                """,
                (
                    job["id"],
                    result["eligibility"],
                    result["experience_level"],
                    json.dumps(result["reasons"]),
                ),
            )

            screened += 1

    return {"screened": screened}


@router.get("/screening")
def list_screening_results():
    with connect() as db:
        rows = db.execute(
            """
            SELECT j.*, s.eligibility, s.experience_level,
                   s.reasons, s.screened_at
            FROM screening_results s
            JOIN jobs j ON j.id = s.job_id
            ORDER BY j.id DESC
            """
        ).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        item["reasons"] = json.loads(item["reasons"])
        results.append(item)

    return results


@router.get("/screening/eligible")
def list_eligible_jobs():
    with connect() as db:
        rows = db.execute(
            """
            SELECT j.*, s.eligibility, s.experience_level,
                   s.reasons, s.screened_at
            FROM screening_results s
            JOIN jobs j ON j.id = s.job_id
            WHERE s.eligibility = 'eligible'
            ORDER BY j.id DESC
            """
        ).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        item["reasons"] = json.loads(item["reasons"])
        results.append(item)

    return results
