from types import SimpleNamespace

import pytest

from backend.app.services.llm import GeminiProvider
from backend.app.services.search import TavilySearchProvider
from backend.config import SETTINGS


def test_gemini_analysis_uses_stateless_json_interaction() -> None:
    class FakeInteractions:
        def __init__(self) -> None:
            self.calls: list[dict] = []

        def create(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(output_text='{"answer":"hello"}')

    class FakeClient:
        def __init__(self) -> None:
            self.interactions = FakeInteractions()

    client = FakeClient()
    provider = GeminiProvider(
        api_key="test-key",
        model="gemini-test",
        client=client,
    )

    assert provider.analyze("Say hello") == {"answer": "hello"}
    assert client.interactions.calls == [
        {
            "model": "gemini-test",
            "input": "Say hello",
            "response_format": {"type": "text", "mime_type": "application/json"},
            "store": False,
        }
    ]


def test_tavily_search_normalizes_unique_http_results(monkeypatch) -> None:
    calls = []

    class FakeResponse:
        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return {
                "results": [
                    {
                        "title": "Example About",
                        "url": "https://example.com/about",
                        "content": "Company profile",
                    },
                    {
                        "title": "Duplicate",
                        "url": "https://example.com/about",
                        "content": "Duplicate result",
                    },
                    {
                        "title": "Invalid",
                        "url": "javascript:alert(1)",
                        "content": "Invalid URL",
                    },
                ]
            }

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setattr("backend.app.services.search.requests.post", fake_post)
    provider = TavilySearchProvider(api_key="test-key")

    results = provider.search("company website", max_results=3)

    assert results == [
        {
            "title": "Example About",
            "url": "https://example.com/about",
            "content": "Company profile",
        }
    ]
    assert calls == [
        (
            "https://api.tavily.com/search",
            {
                "json": {
                    "api_key": "test-key",
                    "query": "company website",
                    "max_results": 3,
                    "search_depth": "basic",
                },
                "timeout": 30,
            },
        )
    ]


def test_tavily_search_requires_an_api_key(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "tavily_api_key", "")
    with pytest.raises(RuntimeError, match="TAVILY_API_KEY"):
        TavilySearchProvider(api_key="").search("company profile")


def test_tavily_search_surfaces_api_errors_without_leaking_key(monkeypatch) -> None:
    class FakeResponse:
        def raise_for_status(self) -> None:
            raise ValueError("request failed for secret-key")

    monkeypatch.setattr(
        "backend.app.services.search.requests.post",
        lambda *args, **kwargs: FakeResponse(),
    )
    provider = TavilySearchProvider(api_key="secret-key")

    with pytest.raises(RuntimeError, match=r"\[REDACTED\]"):
        provider.search("company profile")
