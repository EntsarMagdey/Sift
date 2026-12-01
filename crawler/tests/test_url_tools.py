import unittest

from crawler import url_tools
from crawler.tests.fake_wiki import make_article_html


class TestIsValidUrl(unittest.TestCase):
    # The same list you used in wikipedia_practice.py, with expected answers.

    def test_good_articles(self):
        self.assertTrue(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Computer_science"))
        self.assertTrue(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Database"))
        # A colon inside a normal title is fine (it is not a namespace)
        self.assertTrue(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Star_Trek:_Voyager"))
        # Real article that ends with ".js" - must NOT be blocked (see README, change #1)
        self.assertTrue(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Node.js"))

    def test_wrong_site_or_scheme(self):
        self.assertFalse(url_tools.is_valid_url("https://ar.wikipedia.org/wiki/Computer"))
        self.assertFalse(url_tools.is_valid_url("http://en.wikipedia.org/wiki/Database"))

    def test_not_articles(self):
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/w/index.php"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/User:Ahmed"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/User_talk:Ahmed"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Category%3AScience"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Special:Random"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/File:Cat.jpg"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Talk:Database"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/Main_Page"))
        self.assertFalse(url_tools.is_valid_url("https://en.wikipedia.org/wiki/"))


class TestNormalizeUrl(unittest.TestCase):
    # The same list you used in wiki_normalization_practice.py.

    def test_same_article_different_spellings(self):
        expected = "https://en.wikipedia.org/wiki/Computer_science"
        for url in (
            "https://en.wikipedia.org/wiki/Computer_science",
            "https://en.wikipedia.org/wiki/Computer%20science",
            "https://en.wikipedia.org/wiki/Computer science",
            "https://en.wikipedia.org/wiki/Computer_science#History",
            "https://en.wikipedia.org:443/wiki/Computer_science",
        ):
            self.assertEqual(url_tools.normalize_url(url), expected)

    def test_queries_are_rejected(self):
        self.assertIsNone(url_tools.normalize_url("https://en.wikipedia.org/wiki/Database?action=edit"))
        self.assertIsNone(url_tools.normalize_url("https://en.wikipedia.org/wiki/Database?oldid=123"))

    def test_other_site_is_rejected(self):
        self.assertIsNone(url_tools.normalize_url("https://ar.wikipedia.org/wiki/Database"))

    def test_special_characters_are_kept_consistent(self):
        self.assertEqual(url_tools.normalize_url("https://en.wikipedia.org/wiki/Python_(programming_language)"),
                         "https://en.wikipedia.org/wiki/Python_(programming_language)")
        self.assertEqual(url_tools.normalize_url("https://en.wikipedia.org/wiki/C++"),
                         "https://en.wikipedia.org/wiki/C%2B%2B")

    def test_encoded_and_decoded_forms_become_equal(self):
        a = url_tools.normalize_url("https://en.wikipedia.org/wiki/Category%3AScience")
        b = url_tools.normalize_url("https://en.wikipedia.org/wiki/Category:Science")
        self.assertEqual(a, b)

    def test_empty_title(self):
        self.assertIsNone(url_tools.normalize_url("https://en.wikipedia.org/wiki/"))
        self.assertIsNone(url_tools.normalize_url("https://en.wikipedia.org/wiki/___"))


class TestExtractLinks(unittest.TestCase):

    def test_keeps_only_valid_unique_article_links(self):
        html = make_article_html(
            "Page", ["Database", "Database", "Algorithm"],
            extra_links=("/wiki/Category:Science", "/wiki/User:Ahmed",
                         "https://ar.wikipedia.org/wiki/Computer",
                         "/w/index.php?title=X&action=edit", "#History",
                         "/wiki/Computer%20science#History"))
        links = url_tools.extract_links(html, "https://en.wikipedia.org/wiki/Page")

        self.assertEqual(links, [
            "https://en.wikipedia.org/wiki/Database",
            "https://en.wikipedia.org/wiki/Algorithm",
            "https://en.wikipedia.org/wiki/Computer_science",
        ])

    def test_ignores_links_outside_article_body(self):
        html = ('<html><body><a href="/wiki/Menu_Link">menu</a>'
                '<div id="mw-content-text"><a href="/wiki/Inside">in</a></div></body></html>')
        links = url_tools.extract_links(html, "https://en.wikipedia.org/wiki/Page")
        self.assertEqual(links, ["https://en.wikipedia.org/wiki/Inside"])


if __name__ == "__main__":
    unittest.main()
