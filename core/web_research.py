"""Provider-agnostic live web search and page content extraction for Research Agent."""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass

import aiohttp
from bs4 import BeautifulSoup

DDG_HTML_URL = "https://html.duckduckgo.com/html/"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


@dataclass(frozen=True)
class SearchResult:
    """Single web search hit."""

    title: str
    url: str
    snippet: str


@dataclass(frozen=True)
class FetchedSource:
    """Verified source page with extracted readable excerpt."""

    title: str
    url: str
    snippet: str
    excerpt: str
    accessible: bool = True


def _decode_ddg_redirect(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        params = urllib.parse.parse_qs(parsed.query)
        target = (params.get("uddg") or [""])[0]
        return urllib.parse.unquote(target)
    return href


def parse_ddg_html(html: str, max_results: int = 5) -> list[SearchResult]:
    """Parse DuckDuckGo HTML search page into structured SearchResult items."""
    if not html or not html.strip():
        return []

    soup = BeautifulSoup(html, "html.parser")
    results: list[SearchResult] = []
    seen_urls: set[str] = set()

    for block in soup.select(".result"):
        link = block.select_one("a.result__a")
        if link is None:
            continue
        url = _decode_ddg_redirect(str(link.get("href") or "")).strip()
        if not url.startswith(("http://", "https://")) or url in seen_urls:
            continue
        title = " ".join(link.get_text(" ", strip=True).split())
        snippet_el = block.select_one(".result__snippet")
        snippet = " ".join(snippet_el.get_text(" ", strip=True).split()) if snippet_el else ""
        seen_urls.add(url)
        results.append(SearchResult(title=title or url, url=url, snippet=snippet))
        if len(results) >= max_results:
            break

    return results


def extract_readable_text(html: str, max_chars: int = 1600) -> str:
    """Strip scripts/styles/nav chrome and return concise readable text."""
    if not html or not html.strip():
        return ""

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        tag.decompose()

    text = " ".join(soup.get_text(" ", strip=True).split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


async def search_web(
    query: str,
    max_results: int = 4,
    timeout_seconds: float = 15.0,
) -> list[SearchResult]:
    """Run a live web search via DuckDuckGo HTML endpoint."""
    clean_query = query.strip()
    if not clean_query:
        return []

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"}
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.post(DDG_HTML_URL, data={"q": clean_query}) as resp:
                if resp.status >= 400:
                    return []
                html = await resp.text(errors="replace")
    except Exception:
        return []

    return parse_ddg_html(html, max_results=max_results)


async def fetch_source_excerpt(
    result: SearchResult,
    max_chars: int = 1400,
    timeout_seconds: float = 12.0,
) -> FetchedSource:
    """Fetch a search hit URL and extract a clean text excerpt."""
    if not result.url.startswith(("http://", "https://")):
        return FetchedSource(
            title=result.title,
            url=result.url,
            snippet=result.snippet,
            excerpt="",
            accessible=False,
        )

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    headers = {"User-Agent": USER_AGENT}
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(result.url, allow_redirects=True) as resp:
                if resp.status >= 400:
                    return FetchedSource(
                        title=result.title,
                        url=result.url,
                        snippet=result.snippet,
                        excerpt="",
                        accessible=False,
                    )
                ctype = (resp.headers.get("Content-Type") or "").lower()
                if "html" not in ctype and "text" not in ctype:
                    return FetchedSource(
                        title=result.title,
                        url=result.url,
                        snippet=result.snippet,
                        excerpt=result.snippet,
                        accessible=True,
                    )
                body = await resp.text(errors="replace")
    except Exception:
        return FetchedSource(
            title=result.title,
            url=result.url,
            snippet=result.snippet,
            excerpt="",
            accessible=False,
        )

    excerpt = extract_readable_text(body, max_chars=max_chars)
    return FetchedSource(
        title=result.title,
        url=result.url,
        snippet=result.snippet,
        excerpt=excerpt or result.snippet,
        accessible=bool(excerpt or result.snippet),
    )
