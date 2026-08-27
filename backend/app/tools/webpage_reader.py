import hashlib
import re

import httpx
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ResearchOS/1.0; +https://researchos.ai)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

MAX_CONTENT_LENGTH = 12_000  # chars sent to LLM


async def fetch_page(url: str) -> dict | None:
    try:
        async with httpx.AsyncClient(
            timeout=15,
            follow_redirects=True,
            headers=HEADERS,
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                return None
            html = resp.text
    except Exception:
        return None

    return _parse_html(html, url)


def _parse_html(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    # Remove noise
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "iframe"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    # Try article/main first
    content_el = soup.find("article") or soup.find("main") or soup.find("body")
    raw_text = content_el.get_text(separator="\n") if content_el else soup.get_text(separator="\n")

    # Clean up whitespace
    lines = [line.strip() for line in raw_text.splitlines()]
    text = "\n".join(line for line in lines if len(line) > 40)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    text = text[:MAX_CONTENT_LENGTH]

    content_hash = hashlib.sha256(text.encode()).hexdigest()[:16]

    return {
        "url": url,
        "title": title,
        "text": text,
        "content_hash": content_hash,
    }
