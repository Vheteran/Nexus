import json
import urllib.error
import urllib.parse
import urllib.request

from .jobicy import clean_html


API_URL = "https://himalayas.app/jobs/api/search"


def fetch_jobs(query=None, count=20, country="ZA"):
    """Retrieve remote jobs available to applicants in a country."""

    params = {
        "country": country,
        "sort": "recent",
        "page": 1
    }

    if query:
        params["q"] = query

    url = f"{API_URL}?{urllib.parse.urlencode(params)}"

    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json"},
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        jobs = []

        for item in data.get("jobs", [])[:count]:
            title = item.get("title", "").strip()
            company = item.get("companyName", "").strip()

            if not title or not company:
                continue

            locations = item.get("locationRestrictions", [])

            jobs.append({
                "company": company,
                "title": title,
                "location": ", ".join(locations) if locations else "Worldwide",
                "platform": "Himalayas",
                "url": item.get("applicationLink", ""),
                "description": clean_html(item.get("description", "")),
                "source_id": str(item.get("guid", "")),
                "published_at": item.get("pubDate", "")
            })

        return jobs

    except urllib.error.HTTPError as err:
        raise RuntimeError(f"Himalayas API returned HTTP {err.code}")

    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Could not connect to Himalayas.")

    except (ValueError, KeyError, TypeError, AttributeError):
        raise RuntimeError("Himalayas returned an invalid response.")