import asyncio

from app.agents.base import AgentResult, ResearchAgent
from app.core.config import settings
from app.tools.web_search import SearchResult, search
from app.tools.webpage_reader import fetch_page


class WebResearchAgent(ResearchAgent):
    name = "researcher"

    async def execute(self, state, queries: list[str], dimension: str) -> AgentResult:
        all_results: list[SearchResult] = []
        seen_urls: set[str] = set()

        # Deduplicate across already-found sources
        for s in state.sources:
            seen_urls.add(s["url"])

        # Run searches concurrently
        search_tasks = [search(q, max_results=5) for q in queries]
        search_batches = await asyncio.gather(*search_tasks, return_exceptions=True)

        for batch in search_batches:
            if isinstance(batch, Exception):
                continue
            for result in batch:
                if result.url not in seen_urls:
                    seen_urls.add(result.url)
                    all_results.append(result)

        # Fetch pages concurrently (limit to top N)
        top_results = all_results[: settings.MAX_SOURCES_PER_TASK * 2]
        fetch_tasks = [fetch_page(r.url) for r in top_results]
        pages = await asyncio.gather(*fetch_tasks, return_exceptions=True)

        fetched = []
        for result, page in zip(top_results, pages):
            if isinstance(page, Exception) or page is None:
                continue
            if len(page.get("text", "")) < 200:
                continue
            fetched.append({
                "url": result.url,
                "title": page["title"] or result.title,
                "domain": result.domain,
                "snippet": result.snippet,
                "text": page["text"],
                "content_hash": page["content_hash"],
                "source_type": _classify_source(result.domain),
            })

        return AgentResult(
            success=True,
            data={
                "dimension": dimension,
                "sources_found": len(all_results),
                "sources_fetched": len(fetched),
                "pages": fetched,
            },
        )


def _classify_source(domain: str) -> str:
    official_patterns = ["apache.org", "docs.", "documentation.", "readthedocs"]
    academic_patterns = ["arxiv.org", "acm.org", "ieee.org", "scholar."]
    if any(p in domain for p in official_patterns):
        return "documentation"
    if any(p in domain for p in academic_patterns):
        return "academic"
    return "web"
