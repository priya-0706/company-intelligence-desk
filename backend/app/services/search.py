"""Tavily web search provider."""

from abc import ABC, abstractmethod
from urllib.parse import urlparse

import requests

from backend.config import SETTINGS


class SearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Return search results with title, url, and content."""


class TavilySearchProvider(SearchProvider):
    endpoint = "https://api.tavily.com/search"

    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key or SETTINGS.tavily_api_key

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        if not self.api_key:
            raise RuntimeError(
                "Tavily search is not configured. Set TAVILY_API_KEY in .env."
            )
        if not 1 <= max_results <= 20:
            raise ValueError("Tavily max_results must be between 1 and 20.")

        try:
            response = requests.post(
                self.endpoint,
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": max_results,
                    "search_depth": "basic",
                },
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            message = str(exc).replace(self.api_key, "[REDACTED]")
            raise RuntimeError(f"Tavily search failed: {message}") from exc

        results: list[dict] = []
        seen_urls: set[str] = set()
        raw_results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(raw_results, list):
            raise RuntimeError("Tavily search returned an invalid results payload.")

        for item in raw_results:
            if not isinstance(item, dict):
                continue
            url = item.get("url", "")
            parsed = urlparse(url) if isinstance(url, str) else None
            if (
                parsed is None
                or parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or url in seen_urls
            ):
                continue
            seen_urls.add(url)
            results.append(
                {
                    "title": str(item.get("title") or parsed.netloc),
                    "url": url,
                    "content": str(item.get("content") or ""),
                }
            )
            if len(results) >= max_results:
                break
        return results
