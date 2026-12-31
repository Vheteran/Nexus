
import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv()


def generate_text(prompt: str, as_json: bool = False) -> str:
    """Send a prompt to the configured AI provider."""

    provider = os.getenv("NEXUS_AI_PROVIDER", "gemini").lower()

    if provider != "gemini":
        raise HTTPException(503, f"Unsupported AI provider: {provider}")

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not api_key:
        raise HTTPException(503, "Gemini API key is missing.")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"models/{model}:generateContent"
    )

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.2
        }
    }

    if as_json:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["candidates"][0]["content"]["parts"][0]["text"].strip()

    except urllib.error.HTTPError as err:
        raise HTTPException(
            502,
            f"Gemini API error: HTTP {err.code}"
        )

    except (urllib.error.URLError, TimeoutError):
        raise HTTPException(503, "Could not connect to Gemini.")

    except (KeyError, IndexError, TypeError, ValueError):
        raise HTTPException(502, "Gemini returned an unusable response.")