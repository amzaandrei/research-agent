"""Search and fetch helpers. DuckDuckGo for queries, httpx + BeautifulSoup
for lightweight page-text extraction."""

from __future__ import annotations

import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

USER_AGENT = "research-agent/0.1 (+https://example.invalid)"


def search_web(query: str, *, max_results: int = 5) -> list[dict]:
    with DDGS() as ddgs:
        return list(ddgs.text(query, max_results=max_results))


def fetch_page_text(
    url: str | None, *, timeout: float = 10.0, max_chars: int = 4000
) -> str | None:
    if not url:
        return None
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            r = client.get(url, headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            text = " ".join(soup.get_text(separator=" ").split())
            return text[:max_chars] if text else None
    except Exception:
        return None
