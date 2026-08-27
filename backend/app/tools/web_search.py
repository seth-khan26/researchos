import asyncio
from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass
class SearchResult:
    url: str
    title: str
    snippet: str
    domain: str


async def search(query: str, max_results: int = 8) -> list[SearchResult]:
    if settings.TAVILY_API_KEY:
        return await _tavily_search(query, max_results)
    return await _ddg_search(query, max_results)


async def _tavily_search(query: str, max_results: int) -> list[SearchResult]:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": settings.TAVILY_API_KEY,
                "query": query,
                "max_results": max_results,
                "include_domains": [],
                "exclude_domains": [],
            },
        )
        resp.raise_for_status()
        data = resp.json()

    results = []
    for r in data.get("results", []):
        url = r.get("url", "")
        domain = _extract_domain(url)
        results.append(SearchResult(
            url=url,
            title=r.get("title", ""),
            snippet=r.get("content", ""),
            domain=domain,
        ))
    return results


async def _ddg_search(query: str, max_results: int) -> list[SearchResult]:
    loop = asyncio.get_event_loop()

    def _sync_search():
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results))

    raw = await loop.run_in_executor(None, _sync_search)
    results = []
    for r in raw:
        url = r.get("href", "")
        domain = _extract_domain(url)
        results.append(SearchResult(
            url=url,
            title=r.get("title", ""),
            snippet=r.get("body", ""),
            domain=domain,
        ))
    return results


def _extract_domain(url: str) -> str:
    try:
        from urllib.parse import urlparse
        return urlparse(url).netloc.removeprefix("www.")
    except Exception:
        return ""
