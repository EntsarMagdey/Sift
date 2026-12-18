"""Tests for HTML parsing and language detection."""

import os
import tempfile
import unittest

from parser.html_parser import parse_html
from parser.language_detector import detect_language, is_english
from parser.text_cleaning import SECTION_END

PAGE = """<html><head><title>Data mining - Wikipedia</title><script>var x = 1;</script></head>
<body>
<div class="mw-parser-output"><p>An older copy that is not the article.</p></div>
<div class="mw-parser-output">
  <p>Data mining finds patterns in large data sets.<sup>[1]</sup></p>
  <table><tr><td>Infobox text</td></tr></table>
  <figure><figcaption>A picture</figcaption></figure>
  <nav>Navigation links</nav>
  <style>.x { color: red }</style>
  <h2>History</h2><span>[ <a href="#">edit</a> ]</span>
  <p>The term appeared in the 1990s.</p>
  <h2>References</h2><span>[ <a href="#">edit</a> ]</span>
  <p>Smith, J. (2001). A book.</p>
</div>
</body></html>"""


class ParseHtmlTest(unittest.TestCase):
    def parse(self, html):
        handle, path = tempfile.mkstemp(suffix=".html")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(html)
        self.addCleanup(os.remove, path)
        return parse_html(path)

    def test_title_and_article_text(self):
        result = self.parse(PAGE)
        self.assertEqual(result["title"], "Data mining - Wikipedia")
        self.assertIn("Data mining finds patterns in large data sets.", result["content"])
        self.assertIn("The term appeared in the 1990s.", result["content"])

    def test_the_last_article_block_is_used(self):
        self.assertNotIn("older copy", self.parse(PAGE)["content"])

    def test_code_tables_notes_and_navigation_are_dropped(self):
        content = self.parse(PAGE)["content"]
        for left_out in ("var x", "color: red", "Infobox", "A picture", "Navigation", "[1]"):
            self.assertNotIn(left_out, content)

    def test_edit_links_and_closing_sections_are_dropped(self):
        content = self.parse(PAGE)["content"]
        self.assertNotIn("edit", content)
        self.assertNotIn("Smith", content)
        self.assertIn("History" + SECTION_END, content)

    def test_a_page_without_an_article(self):
        result = self.parse("<html><head><title>Empty</title></head><body><p>Hi</p></body></html>")
        self.assertEqual(result, {"title": "Empty", "content": ""})


class LanguageTest(unittest.TestCase):
    def test_english_is_recognised(self):
        self.assertTrue(is_english("Data mining is the process of finding patterns in large collections of data."))

    def test_other_languages_are_not_english(self):
        self.assertFalse(is_english("Die Datenanalyse ist ein Teilgebiet der Statistik und wird in vielen Bereichen eingesetzt."))

    def test_short_or_empty_text_is_unknown(self):
        self.assertEqual(detect_language(""), "unknown")
        self.assertEqual(detect_language("too short"), "unknown")


if __name__ == "__main__":
    unittest.main()
