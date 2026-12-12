"""Google Search grounding via the Gemini Interactions API."""

from abc import ABC, abstractmethod
from urllib.parse import urlparse

from google import genai

from backend.config import SETTINGS


class SearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Return search results with title, url, and content."""


class GeminiGoogleSearchProvider(SearchProvider):
    def __init__(
        self, api_key: str = "", model: str = "", client=None
    ) -> None:
        self.api_key = api_key or SETTINGS.gemini_api_key
        self.model = model or SETTINGS.gemini_model
        self.client = client or (
            genai.Client(api_key=self.api_key) if self.api_key else None
        )

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        if self.client is None:
            return []
        try:
            interaction = self.client.interactions.create(
                model=self.model,
                input=(
                    "Search the web for reliable sources relevant to this query. "
                    "Use Google Search and cite source URLs in your answer.\n"
                    f"Query: {query}"
                ),
                tools=[{"type": "google_search"}],
                store=False,
            )
        except Exception as exc:
            message = str(exc).replace(self.api_key, "[REDACTED]")
            raise RuntimeError(f"Gemini Google Search failed: {message}") from exc

        results: list[dict] = []
        seen_urls: set[str] = set()
        for step in interaction.steps or []:
            if getattr(step, "type", None) != "model_output":
                continue
            for block in getattr(step, "content", None) or []:
                text = getattr(block, "text", "") or ""
                for citation in getattr(block, "annotations", None) or []:
                    if getattr(citation, "type", None) != "url_citation":
                        continue
                    url = getattr(citation, "url", "") or ""
                    parsed = urlparse(url)
                    if (
                        parsed.scheme not in {"http", "https"}
                        or not parsed.netloc
                        or url in seen_urls
                    ):
                        continue
                    seen_urls.add(url)
                    start = getattr(citation, "start_index", 0) or 0
                    end = getattr(citation, "end_index", 0) or 0
                    results.append(
                        {
                            "title": getattr(citation, "title", "") or parsed.netloc,
                            "url": url,
                            "content": text[start:end],
                        }
                    )
                    if len(results) >= max_results:
                        return results
        return results
