"""Web search provider and Tavily implementation."""

from abc import ABC, abstractmethod

from config import SETTINGS


class SearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Return search results with title, url, and content."""


class TavilySearchProvider(SearchProvider):
    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key or SETTINGS.tavily_api_key

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        if not self.api_key:
            return []
        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=self.api_key)
            response = client.search(query=query, max_results=max_results)
            return [
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                }
                for item in response.get("results", [])
            ]
        except Exception as exc:
            raise RuntimeError(f"Tavily search failed: {exc}") from exc
