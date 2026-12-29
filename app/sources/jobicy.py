import json
import urllib.error
import urllib.parse
import urllib.request

from html.parser import HTMLParser


API_URL = "https://jobicy.com/api/jobs"


class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)

    def get_text(self):
        return " ".join(self.text).strip()


def clean_html(value: str) -> str:
    parser = HTMLStripper()
    parser.feed(value or "")
    return parser.get_text()


def fetch_jobs(tag=None, geo=None, count=50):
    """Retrieve public job listings from Jobicy."""

    params = {"count": min(max(int(count), 1), 100)}

    if tag:
        params["tag"] = tag

    if geo:
        params["geo"] = geo

    url = f"{API_URL}?{urllib.parse.urlencode(params)}"

    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json"},
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        if data.get("success") is False:
            raise RuntimeError("Jobicy returned an unsuccessful response.")

        jobs = []

        for item in data.get("jobs", []):
            title = item.get("jobTitle", "").strip()
            company = item.get("companyName", "").strip()

            if not title or not company:
                continue

            jobs.append({
                "company": company,
                "title": title,
                "location": item.get("jobGeo", ""),
                "platform": "Jobicy",
                "url": item.get("url", ""),
                "description": clean_html(
                    item.get("jobDescription", "")
                ),
                "source_id": str(item.get("id", "")),
                "published_at": item.get("pubDate", "")
            })

        return jobs

    except urllib.error.HTTPError as err:
        raise RuntimeError(
            f"Jobicy API returned HTTP {err.code}"
        )

    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Could not connect to Jobicy.")

    except (ValueError, KeyError, TypeError):
        raise RuntimeError("Jobicy returned an invalid response.")