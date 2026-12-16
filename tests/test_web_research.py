"""Unit tests for live web search HTML parsing and text extraction."""
from __future__ import annotations

import unittest

from core.web_research import (
    SearchResult,
    extract_readable_text,
    fetch_source_excerpt,
    parse_ddg_html,
)


SAMPLE_DDG_HTML = """
<html><body>
  <div class="result">
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fzpl-guide">ZPL Label Guide</a>
    <a class="result__snippet">Thermal printer ZPL basics and Python examples.</a>
  </div>
  <div class="result">
    <a class="result__a" href="https://example.com/zpl-guide">Duplicate Link</a>
    <a class="result__snippet">Should be deduplicated.</a>
  </div>
  <div class="result">
    <a class="result__a" href="https://docs.python.org/3/">Python Docs</a>
    <a class="result__snippet">Official Python documentation.</a>
  </div>
</body></html>
"""


class TestWebResearch(unittest.IsolatedAsyncioTestCase):
    def test_parse_ddg_html_decodes_and_deduplicates(self) -> None:
        results = parse_ddg_html(SAMPLE_DDG_HTML, max_results=5)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].url, "https://example.com/zpl-guide")
        self.assertEqual(results[0].title, "ZPL Label Guide")
        self.assertIn("Thermal printer", results[0].snippet)
        self.assertEqual(results[1].url, "https://docs.python.org/3/")

    def test_parse_ddg_html_empty_input(self) -> None:
        self.assertEqual(parse_ddg_html(""), [])

    def test_extract_readable_text_strips_chrome(self) -> None:
        html = (
            "<html><head><style>body{color:red}</style></head>"
            "<body><nav>Menu</nav><script>alert(1)</script>"
            "<main><h1>Etiket</h1><p>Termal yazıcı rehberi.</p></main>"
            "<footer>Alt bilgi</footer></body></html>"
        )
        text = extract_readable_text(html, max_chars=200)
        self.assertIn("Etiket", text)
        self.assertIn("Termal yazıcı rehberi.", text)
        self.assertNotIn("alert", text)
        self.assertNotIn("Menu", text)

    def test_extract_readable_text_truncates(self) -> None:
        html = "<p>" + ("a " * 200) + "</p>"
        text = extract_readable_text(html, max_chars=40)
        self.assertLessEqual(len(text), 40)
        self.assertTrue(text.endswith("..."))

    async def test_fetch_source_excerpt_rejects_invalid_scheme(self) -> None:
        bad = SearchResult(title="Bad", url="javascript:alert(1)", snippet="nope")
        fetched = await fetch_source_excerpt(bad)
        self.assertFalse(fetched.accessible)
        self.assertEqual(fetched.excerpt, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
