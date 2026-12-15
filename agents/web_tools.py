"""Yerel web araçları: DuckDuckGo araması + sayfa metni çıkarma.

Bu araçlar Claude Agent SDK'nın in-process MCP sunucusu olarak çalışır;
ağ isteğini bizim Python sürecimiz yapar, böylece sunucu taraflı
WebSearch/WebFetch desteği olmayan ağ geçitlerinde de araştırma çalışabilir.
"""
from __future__ import annotations

import asyncio
import html as html_lib
import ipaddress
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MCP_TOOL_NAMES = ["mcp__web__search", "mcp__web__fetch"]
MAX_BYTES = 1_500_000
_SERVER = None
_FETCH_CACHE: dict[str, str] = {}
_FETCH_ORDER: list[str] = []


# --------------------------------------------------------------------- HTTP
def _http_get(url: str, timeout: float = 15.0) -> tuple[bytes, str, str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(MAX_BYTES)
        charset = resp.headers.get_content_charset() or ""
        content_type = (resp.headers.get_content_type() or "").lower()
        final_url = resp.geturl()
    return raw, charset, content_type, final_url


def _decode(raw: bytes, header_charset: str) -> str:
    charset = header_charset
    if not charset:
        head = raw[:4096].decode("ascii", errors="ignore")
        match = re.search(r'charset=["\']?([\w-]+)', head, re.I)
        charset = match.group(1) if match else "utf-8"
    try:
        return raw.decode(charset, errors="ignore")
    except LookupError:
        return raw.decode("utf-8", errors="ignore")


# --------------------------------------------------------------- DDG search
class _DDGParser(HTMLParser):
    """html.duckduckgo.com sonuç sayfasından başlık/URL/özet çıkarır."""

    def __init__(self):
        super().__init__()
        self.results: list[dict] = []
        self._current: dict | None = None
        self._in_snippet = False
        self._snippet = ""

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        data = dict(attrs)
        classes = data.get("class") or ""
        if "result__a" in classes:
            self._current = {"url": data.get("href", ""), "title": ""}
        elif "result__snippet" in classes:
            self._in_snippet = True
            self._snippet = ""

    def handle_endtag(self, tag):
        if tag != "a":
            return
        if self._in_snippet:
            if self.results:
                self.results[-1]["snippet"] = self._snippet.strip()
            self._in_snippet = False
        elif self._current is not None:
            self._current["title"] = re.sub(r"\s+", " ", self._current["title"]).strip()
            self.results.append(self._current)
            self._current = None

    def handle_data(self, data):
        if self._in_snippet:
            self._snippet += data
        elif self._current is not None:
            self._current["title"] += data


def _clean_ddg_url(href: str) -> str:
    href = html_lib.unescape(href or "").strip()
    if href.startswith("//"):
        href = "https:" + href
    if "duckduckgo.com/l/" in href:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        if query.get("uddg"):
            return urllib.parse.unquote(query["uddg"][0])
    return href


def _search_lite(query: str, max_results: int) -> list[dict]:
    url = "https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote_plus(query)
    raw, charset, _ctype, _final = _http_get(url)
    text = _decode(raw, charset)
    results: list[dict] = []
    pattern = re.compile(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
    for href, title_html in pattern.findall(text):
        href = html_lib.unescape(href)
        if "duckduckgo.com" in urllib.parse.urlparse(href).netloc:
            continue
        title = re.sub(r"<[^>]+>", " ", title_html)
        title = html_lib.unescape(re.sub(r"\s+", " ", title)).strip()
        if title:
            results.append({"title": title, "url": href, "snippet": ""})
        if len(results) >= max_results:
            break
    return results


def _search_sync(query: str, max_results: int) -> list[dict]:
    max_results = max(1, min(10, max_results))
    results: list[dict] = []
    try:
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(query)
        raw, charset, _ctype, _final = _http_get(url)
        parser = _DDGParser()
        parser.feed(_decode(raw, charset))
        results = parser.results
    except Exception:
        results = []

    cleaned: list[dict] = []
    seen = set()
    for item in results:
        url = _clean_ddg_url(item.get("url", ""))
        if not url.startswith("http") or url in seen:
            continue
        seen.add(url)
        cleaned.append({
            "title": item.get("title", "").strip() or url,
            "url": url,
            "snippet": re.sub(r"\s+", " ", item.get("snippet", "")).strip()[:260],
        })
        if len(cleaned) >= max_results:
            break

    if not cleaned:
        try:
            cleaned = _search_lite(query, max_results)
        except Exception:
            cleaned = []
    return cleaned


# ---------------------------------------------------------------- web fetch
class _TextExtractor(HTMLParser):
    BLOCK = {
        "p", "div", "br", "li", "ul", "ol", "tr", "table", "section", "article",
        "header", "footer", "main", "h1", "h2", "h3", "h4", "h5", "h6", "pre",
        "blockquote",
    }
    SKIP = {"script", "style", "noscript", "svg", "head", "template"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)

    def text(self) -> str:
        raw = "".join(self.parts)
        raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
        raw = re.sub(r"\n\s*\n+", "\n\n", raw)
        return raw.strip()


def _validate_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Yalnızca http/https URL'leri desteklenir")
    host = parsed.hostname
    if not host:
        raise ValueError("Geçersiz URL")
    if host == "localhost" or host.endswith(".local"):
        raise ValueError("Yerel adresler engelli")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Özel/yerel IP adresleri engelli")
    except ValueError as exc:
        if "engelli" in str(exc):
            raise
    return parsed.geturl()


def _fetch_sync(url: str, max_chars: int) -> str:
    url = _validate_url(url)
    max_chars = max(1000, min(20000, max_chars))
    if url in _FETCH_CACHE:
        return (
            _FETCH_CACHE[url][:max_chars]
            + "\n\n(Not: bu URL daha önce alındı. Tekrar getirme; başka kaynak kullan.)"
        )
    raw, charset, content_type, final_url = _http_get(url)

    if "pdf" in content_type or "octet-stream" in content_type:
        return (
            f"URL: {final_url}\nİçerik türü: {content_type}\n"
            "PDF/ikili içerik desteklenmiyor; başka bir kaynak dene."
        )

    text = _decode(raw, charset)
    if "html" in content_type or "<html" in text[:600].lower():
        title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
        title = ""
        if title_match:
            title = html_lib.unescape(re.sub(r"\s+", " ", title_match.group(1))).strip()
        extractor = _TextExtractor()
        extractor.feed(text)
        body = extractor.text()
        header = f"Başlık: {title}\nURL: {final_url}\n\n" if title else f"URL: {final_url}\n\n"
        out = header + body
    else:
        out = f"URL: {final_url}\n\n{text.strip()}"

    if len(out) > max_chars:
        out = out[:max_chars] + "\n…(içerik kısaltıldı)"

    _FETCH_CACHE[url] = out
    _FETCH_ORDER.append(url)
    while len(_FETCH_ORDER) > 25:
        old = _FETCH_ORDER.pop(0)
        _FETCH_CACHE.pop(old, None)
    return out


def _format_results(query: str, results: list[dict]) -> str:
    if not results:
        return f"Sonuç bulunamadı. Sorgu: {query}"
    lines = [f"Sorgu: {query}", f"Sonuç sayısı: {len(results)}", ""]
    for i, item in enumerate(results, start=1):
        lines.append(f"{i}. {item['title']}")
        lines.append(f"   {item['url']}")
        if item.get("snippet"):
            lines.append(f"   {item['snippet']}")
        lines.append("")
    return "\n".join(lines).strip()


# ------------------------------------------------------------------ MCP
def build_web_server():
    """SDK in-process MCP sunucusunu (idempotent) oluşturur."""
    global _SERVER
    if _SERVER is not None:
        return _SERVER

    from claude_agent_sdk import create_sdk_mcp_server, tool

    @tool(
        "search",
        "Web'de arama yapar. Başlık, URL ve özet listesi döndürür. "
        "İyi sonuç için sorguyu kısa ve anahtar kelimeli tut.",
        {"query": str, "max_results": int},
    )
    async def search(args):
        query = str(args.get("query") or "").strip()
        try:
            max_results = int(args.get("max_results") or 6)
        except (TypeError, ValueError):
            max_results = 6
        if not query:
            return {"content": [{"type": "text", "text": "HATA: boş sorgu"}]}
        try:
            results = await asyncio.to_thread(_search_sync, query, max_results)
            text = _format_results(query, results)
        except Exception as exc:
            text = f"HATA: arama başarısız ({type(exc).__name__}: {exc})"
        return {"content": [{"type": "text", "text": text}]}

    @tool(
        "fetch",
        "Bir URL'nin içeriğini indirip temiz metne çevirir. "
        "Kaynağı doğrulamak için arama sonuçlarındaki URL'lerle kullan.",
        {"url": str, "max_chars": int},
    )
    async def fetch(args):
        url = str(args.get("url") or "").strip()
        try:
            max_chars = int(args.get("max_chars") or 6000)
        except (TypeError, ValueError):
            max_chars = 6000
        if not url:
            return {"content": [{"type": "text", "text": "HATA: boş URL"}]}
        try:
            text = await asyncio.to_thread(_fetch_sync, url, max_chars)
        except Exception as exc:
            text = f"HATA: içerik alınamadı ({type(exc).__name__}: {exc})"
        return {"content": [{"type": "text", "text": text}]}

    _SERVER = create_sdk_mcp_server(name="web", version="1.0.0", tools=[search, fetch])
    return _SERVER
