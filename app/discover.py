from fastapi import APIRouter, HTTPException

from .sources.jobicy import fetch_jobs as fetch_jobicy
from .sources.himalayas import fetch_jobs as fetch_himalayas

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
        except Exception as err:
            source_errors.append({
                "source": source_name,
                "error": str(err)
            })
            continue

        for item in jobs:
            title = item.get("title", "")
            company = item.get("company", "")
            description = item.get("description", "")

            if not title or not company:
                continue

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
                    location=item.get("location", ""),
                    platform=source_name,
                    url=item.get("url", ""),
                    description=description,
                    source_id=item.get("source_id", ""),
                    published_at=item.get("published_at", "")
                )

                result = add_job(job)

                added.append({
                    "id": result["id"],
                    "title": title,
                    "company": company,
                    "source": source_name,
                    "url": item.get("url", ""),
                    "source_id": item.get("source_id", ""),
                    "published_at": item.get("published_at", "")
                })

            except HTTPException as err:
                if err.status_code == 409:
                    duplicates += 1
                else:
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
        "source_errors": source_errors,
        "sources": ["Jobicy", "Himalayas"]
    }
