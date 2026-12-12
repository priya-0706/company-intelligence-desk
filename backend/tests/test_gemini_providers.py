from types import SimpleNamespace

from backend.app.services.llm import GeminiProvider
from backend.app.services.search import GeminiGoogleSearchProvider
from backend.config import SETTINGS


class FakeInteractions:
    def __init__(self, response) -> None:
        self.response = response
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class FakeClient:
    def __init__(self, response) -> None:
        self.interactions = FakeInteractions(response)


def test_gemini_analysis_uses_stateless_json_interaction() -> None:
    client = FakeClient(SimpleNamespace(output_text='{"answer":"hello"}'))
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


def test_google_search_provider_extracts_unique_http_citations() -> None:
    text = "Official source and another source."
    valid_citation = SimpleNamespace(
        type="url_citation",
        url="https://example.com/about",
        title="Example About",
        start_index=0,
        end_index=15,
    )
    duplicate_citation = SimpleNamespace(
        type="url_citation",
        url="https://example.com/about",
        title="Example About",
        start_index=0,
        end_index=15,
    )
    invalid_citation = SimpleNamespace(
        type="url_citation",
        url="javascript:alert(1)",
        title="Invalid",
        start_index=0,
        end_index=7,
    )
    response = SimpleNamespace(
        steps=[
            SimpleNamespace(
                type="model_output",
                content=[
                    SimpleNamespace(
                        type="text",
                        text=text,
                        annotations=[
                            valid_citation,
                            duplicate_citation,
                            invalid_citation,
                        ],
                    )
                ],
            )
        ]
    )
    client = FakeClient(response)
    provider = GeminiGoogleSearchProvider(
        api_key="test-key",
        model="gemini-test",
        client=client,
    )

    results = provider.search("company website", max_results=3)

    assert results == [
        {
            "title": "Example About",
            "url": "https://example.com/about",
            "content": "Official source",
        }
    ]
    assert client.interactions.calls[0]["tools"] == [{"type": "google_search"}]
    assert client.interactions.calls[0]["store"] is False


def test_google_search_returns_no_results_without_a_key(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "gemini_api_key", "")
    provider = GeminiGoogleSearchProvider(api_key="", model="gemini-test")

    assert provider.search("company profile") == []
