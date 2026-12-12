"""Retrieve and extract readable page text."""

import requests
from bs4 import BeautifulSoup


class WebScraper:
    def fetch(self, url: str, timeout: int = 10) -> dict:
        if not url:
            return {"url": url, "title": "", "text": ""}
        try:
            response = requests.get(url, timeout=timeout, headers={
                "User-Agent": "CompanyResearchAgent/1.0"
            })
            response.raise_for_status()
        except requests.RequestException:
            return {"url": url, "title": "", "text": ""}

        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = " ".join(soup.stripped_strings)
        return {"url": url, "title": title, "text": text[:12000]}
