import logging

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from .sources.jobicy import fetch_jobs as fetch_jobicy
from .sources.himalayas import fetch_jobs as fetch_himalayas


logger = logging.getLogger(__name__)

router = APIRouter()

RED_FLAGS = (
    "registration fee",
    "application fee",
    "pay a fee",
    "send money",
    "upfront payment"
)


@router.post("/discover")
def discover(what: str):
    from .main import Job, add_job

    added = []
    duplicates = 0
    suspicious = []
    source_errors = []
    rejected = []

    sources = {
        "Jobicy": lambda: fetch_jobicy(tag=what, count=50),
        "Himalayas": lambda: fetch_himalayas(
            query=what,
            count=20,
            country="ZA"
        )
    }

    for source_name, fetch_function in sources.items():
        try:
            jobs = fetch_function()

            if not isinstance(jobs, list):
                raise ValueError("Invalid provider response format.")

        except Exception:
            logger.exception(
                "Job discovery failed for source: %s",
                source_name
            )

            source_errors.append({
                "source": source_name,
                "error": "Job source is temporarily unavailable."
            })

            continue

        for item in jobs:

            if not isinstance(item, dict):
                rejected.append({
                    "source": source_name,
                    "reason": "Invalid job record format."
                })
                continue

            title = item.get("title")
            company = item.get("company")

            # Missing or null descriptions are allowed.
            description = item.get("description")

            if description is None:
                description = ""

            if not isinstance(title, str) or not title.strip():
                rejected.append({
                    "source": source_name,
                    "reason": "Missing or invalid job title."
                })
                continue

            if not isinstance(company, str) or not company.strip():
                rejected.append({
                    "source": source_name,
                    "reason": "Missing or invalid company name."
                })
                continue

            if not isinstance(description, str):
                rejected.append({
                    "source": source_name,
                    "title": title,
                    "company": company,
                    "reason": "Invalid job description."
                })
                continue

            # Reject suspicious vacancies before database insertion.
            if any(flag in description.lower() for flag in RED_FLAGS):
                suspicious.append({
                    "title": title,
                    "company": company,
                    "source": source_name
                })
                continue

            try:
                job = Job(
                    company=company,
                    title=title,
                    location=item.get("location", "") or "",
                    platform=source_name,
                    url=item.get("url", "") or "",
                    description=description,
                    source_id=item.get("source_id", "") or "",
                    published_at=item.get("published_at", "") or ""
                )

                result = add_job(job)

                added.append({
                    "id": result["id"],
                    "title": job.title,
                    "company": job.company,
                    "source": source_name,
                    "url": job.url,
                    "source_id": job.source_id,
                    "published_at": job.published_at
                })

            except ValidationError:
                rejected.append({
                    "source": source_name,
                    "title": title,
                    "company": company,
                    "reason": "Job record failed validation."
                })
                continue

            except HTTPException as err:
                if err.status_code == 409:
                    duplicates += 1
                    continue

                raise

    if not added and source_errors and len(source_errors) == len(sources):
        raise HTTPException(
            status_code=502,
            detail={
                "message": "All job sources failed.",
                "errors": source_errors
            }
        )

    return {
        "added": added,
        "total_added": len(added),
        "duplicates": duplicates,
        "suspicious": suspicious,
        "rejected": rejected,
        "source_errors": source_errors,
        "sources": ["Jobicy", "Himalayas"]
    }