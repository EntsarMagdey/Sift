"""
page_checks.py  -  decide if a DOWNLOADED page is a document we keep.

IMPORTANT (team boundary): we use a text sample for language detection and all article paragraphs
for duplicate detection. The REAL HTML parsing is Person 2's job.
"""

import hashlib
import re

from bs4 import BeautifulSoup

from crawler import config


def detect_language(text):
    """
    Use the langdetect library. Returns (language_code, probability).
    Example: ("en", 0.9999)
    """
    # We import inside the function so the other files still work
    # (and can be tested) even if langdetect is not installed yet.
    try:
        from langdetect import detect_langs, DetectorFactory
        from langdetect.lang_detect_exception import LangDetectException
    except ImportError:
        raise RuntimeError(
            "langdetect is not installed. Run:  py -m pip install -r requirements.txt"
        )

    # langdetect is random by default; seed = 0 makes results repeatable
    DetectorFactory.seed = 0

    try:
        results = detect_langs(text)
    except LangDetectException:
        return "unknown", 0.0

    best = results[0]          # the most probable language
    return best.lang, best.prob


def make_content_hash(text):
    """A short fingerprint of the text. Same text -> same fingerprint."""
    cleaned = re.sub(r"\s+", " ", text).strip().lower()
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()


def extract_article_text(soup):
    """Text of article paragraphs for the duplicate check."""
    content = soup.find(id="mw-content-text")
    if content is None:
        return ""

    paragraphs = [p.get_text(" ", strip=True) for p in content.find_all("p")]
    text = " ".join(paragraphs)
    text = re.sub(r"\s+", " ", text).strip()

    return text


def extract_text_sample(soup):
    return extract_article_text(soup)[:config.TEXT_SAMPLE_LENGTH]


def check_page(html_text, detector=detect_language):
    """
    Run all checks on one page. Returns a dictionary:
      accepted, reason, language, language_probability, content_hash
    `detector` can be replaced in tests with a fake function.
    """
    result = {
        "accepted": False,
        "reason": "",
        "language": "",
        "language_probability": 0.0,
        "content_hash": "",
    }

    soup = BeautifulSoup(html_text, "html.parser")

    # Check 1: does the page have an article body at all?
    if soup.find(id="mw-content-text") is None:
        result["reason"] = "not_article"
        return result

    # Check 2: is there enough text to judge the language?
    article_text = extract_article_text(soup)
    text = article_text[:config.TEXT_SAMPLE_LENGTH]
    if len(text) < config.MIN_TEXT_LENGTH:
        result["reason"] = "too_short"
        return result

    # Check 3: is the text really English?
    language, probability = detector(text)
    result["language"] = language
    result["language_probability"] = probability

    if language != config.ENGLISH_CODE or probability < config.MIN_LANGUAGE_PROBABILITY:
        result["reason"] = "not_english"
        return result

    result["content_hash"] = make_content_hash(article_text)
    result["accepted"] = True
    result["reason"] = "ok"
    return result
