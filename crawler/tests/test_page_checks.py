import unittest

from crawler import page_checks
from crawler.tests.fake_wiki import make_article_html, english_text, arabic_text, fake_detector


def langdetect_is_installed():
    try:
        import langdetect  # noqa: F401
        return True
    except ImportError:
        return False


class TestCheckPageWithFakeDetector(unittest.TestCase):
    """These tests do not need langdetect (a fake detector is used)."""

    def test_good_english_article_is_accepted(self):
        html = make_article_html("Database")
        result = page_checks.check_page(html, fake_detector)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["language"], "en")
        self.assertNotEqual(result["content_hash"], "")

    def test_page_without_article_body_is_rejected(self):
        result = page_checks.check_page("<html><body><p>hello</p></body></html>", fake_detector)
        self.assertEqual(result["reason"], "not_article")

    def test_short_article_is_rejected(self):
        result = page_checks.check_page(make_article_html("X", text="Short."), fake_detector)
        self.assertEqual(result["reason"], "too_short")

    def test_arabic_article_is_rejected(self):
        result = page_checks.check_page(make_article_html("Y", text=arabic_text()), fake_detector)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reason"], "not_english")

    def test_low_confidence_is_rejected(self):
        def unsure_detector(text):
            return "en", 0.50
        result = page_checks.check_page(make_article_html("Z"), unsure_detector)
        self.assertEqual(result["reason"], "not_english")

    def test_same_text_gives_same_hash_and_different_text_differs(self):
        h1 = page_checks.make_content_hash("Hello   World")
        h2 = page_checks.make_content_hash("hello world")
        h3 = page_checks.make_content_hash("something else")
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)


@unittest.skipUnless(langdetect_is_installed(), "langdetect is not installed on this machine")
class TestRealLangdetect(unittest.TestCase):
    """These use the REAL langdetect library (run: py -m pip install -r requirements.txt)."""

    def test_english(self):
        language, probability = page_checks.detect_language(english_text("Databases"))
        self.assertEqual(language, "en")
        self.assertGreater(probability, 0.90)

    def test_arabic(self):
        language, _ = page_checks.detect_language(arabic_text())
        self.assertEqual(language, "ar")

    def test_french(self):
        text = ("Ceci est une page écrite en français. Elle contient assez de texte pour que "
                "la détection de la langue fonctionne correctement et sans aucune ambiguïté. ") * 3
        language, _ = page_checks.detect_language(text)
        self.assertEqual(language, "fr")

    def test_full_check_rejects_arabic_and_accepts_english(self):
        good = page_checks.check_page(make_article_html("Database"))
        bad = page_checks.check_page(make_article_html("Y", text=arabic_text()))
        self.assertTrue(good["accepted"])
        self.assertFalse(bad["accepted"])


if __name__ == "__main__":
    unittest.main()
