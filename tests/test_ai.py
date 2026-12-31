import json
import urllib.error

import pytest
from fastapi import HTTPException

from app import ai


def test_missing_api_key(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(HTTPException) as exc:
        ai.generate_text("Test prompt")

    assert exc.value.status_code == 503
    assert "API key is missing" in exc.value.detail


def test_unsupported_provider(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "unsupported")

    with pytest.raises(HTTPException) as exc:
        ai.generate_text("Test prompt")

    assert exc.value.status_code == 503
    assert "Unsupported AI provider" in exc.value.detail


def test_successful_text_response(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return json.dumps({
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "  Generated response  "}
                            ]
                        }
                    }
                ]
            }).encode("utf-8")

    def mock_urlopen(request, timeout):
        assert timeout == 60
        assert request.get_method() == "POST"
        return MockResponse()

    monkeypatch.setattr(ai.urllib.request, "urlopen", mock_urlopen)

    result = ai.generate_text("Test prompt")

    assert result == "Generated response"


def test_json_mode_is_enabled(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return json.dumps({
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": '{"score": 90}'}
                            ]
                        }
                    }
                ]
            }).encode("utf-8")

    def mock_urlopen(request, timeout):
        payload = json.loads(request.data.decode("utf-8"))

        assert payload["generationConfig"]["responseMimeType"] == (
            "application/json"
        )

        return MockResponse()

    monkeypatch.setattr(ai.urllib.request, "urlopen", mock_urlopen)

    result = ai.generate_text("Return JSON", as_json=True)

    assert result == '{"score": 90}'


def test_gemini_http_error(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            url=request.full_url,
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=None
        )

    monkeypatch.setattr(ai.urllib.request, "urlopen", mock_urlopen)

    with pytest.raises(HTTPException) as exc:
        ai.generate_text("Test prompt")

    assert exc.value.status_code == 502
    assert "HTTP 500" in exc.value.detail


@pytest.mark.parametrize(
    "error",
    [
        urllib.error.URLError("Connection failed"),
        TimeoutError("Request timed out")
    ]
)
def test_gemini_connection_errors(monkeypatch, error):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def mock_urlopen(request, timeout):
        raise error

    monkeypatch.setattr(ai.urllib.request, "urlopen", mock_urlopen)

    with pytest.raises(HTTPException) as exc:
        ai.generate_text("Test prompt")

    assert exc.value.status_code == 503
    assert "Could not connect to Gemini" in exc.value.detail


def test_malformed_gemini_response(monkeypatch):
    monkeypatch.setenv("NEXUS_AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return b'{"unexpected": "response"}'

    monkeypatch.setattr(
        ai.urllib.request,
        "urlopen",
        lambda request, timeout: MockResponse()
    )

    with pytest.raises(HTTPException) as exc:
        ai.generate_text("Test prompt")

    assert exc.value.status_code == 502
    assert "unusable response" in exc.value.detail