"""
fake_wiki.py  -  builds fake Wikipedia-like pages and a small fake website.
Used by the tests AND by run_local_demo.py. These pages are INVENTED.
"""

import re

from crawler.tests.fake_http import FakeInternet

BASE = "https://en.wikipedia.org"


def english_text(topic):
    return (
        topic + " is an important subject that many students study at university. "
        "This article explains the main ideas behind " + topic + ", its history, "
        "and the way people use it in everyday life. Researchers continue to write "
        "books and papers about " + topic + ", and teachers often use examples to "
        "help new learners understand it. The article also describes common "
        "questions about " + topic + " and where readers can find more information."
    )


def arabic_text():
    sentence = "هذه صفحة مكتوبة باللغة العربية وتحتوي على نص طويل بما يكفي لاختبار اكتشاف اللغة. "
    return sentence * 6


def fake_detector(text):
    """A simple stand-in for langdetect: Arabic letters -> 'ar', otherwise 'en'."""
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar", 0.99
    return "en", 0.99


def make_article_html(title, link_titles=(), text=None, extra_links=()):
    """Build a page that has the same important parts as a real Wikipedia page."""
    if text is None:
        text = english_text(title)

    links = ""
    for link_title in link_titles:
        links += '<a href="/wiki/' + link_title + '">' + link_title + "</a> "
    for raw_link in extra_links:
        links += '<a href="' + raw_link + '">link</a> '

    return (
        '<html lang="en"><head><title>' + title + " - Wikipedia</title></head><body>"
        '<div id="mw-content-text"><p>' + text + "</p><p>" + links + "</p></div>"
        "</body></html>"
    )


ROBOTS_TEXT = (
    "User-agent: *\n"
    "Disallow: /w/\n"
    "Disallow: /wiki/Special:\n"
    "Disallow: /wiki/Blocked_By_Robots\n"
)


def build_fake_wikipedia(robots_text=ROBOTS_TEXT):
    """
    A tiny fake Wikipedia with every situation we want to test:
      normal articles, a redirect, a 404, an Arabic page, a stub page,
      a duplicate article, a robots-blocked page, and links that must be ignored.
    """
    web = FakeInternet()
    web.add(BASE + "/robots.txt", robots_text)

    ignored_links = (
        "/wiki/Category:Science",                      # category page
        "/wiki/User:Ahmed",                            # user page
        "https://ar.wikipedia.org/wiki/Computer",      # other language site
        "/w/index.php?title=Database&action=edit",     # edit link
        "#History",                                    # fragment only
    )

    web.add(BASE + "/wiki/Computer_science", make_article_html(
        "Computer_science",
        ["Database", "Algorithm", "DB", "Missing_Page", "Arabic_Page",
         "Copy_Of_Algorithm", "Tiny_Stub", "Blocked_By_Robots"],
        extra_links=ignored_links))

    web.add(BASE + "/wiki/Database", make_article_html(
        "Database", ["Algorithm", "Computer_science", "Data_mining"]))

    web.add(BASE + "/wiki/Algorithm", make_article_html(
        "Algorithm", ["Information_retrieval"]))

    web.add(BASE + "/wiki/Data_mining", make_article_html(
        "Data_mining", ["Information_retrieval", "Statistics"]))

    web.add(BASE + "/wiki/Information_retrieval", make_article_html(
        "Information_retrieval", ["Statistics"]))

    web.add(BASE + "/wiki/Statistics", make_article_html("Statistics", []))

    # Redirect: /wiki/DB  ->  /wiki/Database
    web.add(BASE + "/wiki/DB", "", status=301, headers={"Location": "/wiki/Database"})

    # Arabic page on the English domain -> must be rejected by language check
    web.add(BASE + "/wiki/Arabic_Page", make_article_html("Arabic_Page", [], text=arabic_text()))

    # Same article text as Algorithm, different URL -> duplicate
    web.add(BASE + "/wiki/Copy_Of_Algorithm",
            make_article_html("Algorithm", ["Information_retrieval"]))

    # Very short article -> too_short
    web.add(BASE + "/wiki/Tiny_Stub", make_article_html("Tiny_Stub", [], text="Very short."))

    # Missing_Page has no reply -> the fake internet answers 404
    # Blocked_By_Robots exists, but robots.txt forbids it (must never be requested)
    web.add(BASE + "/wiki/Blocked_By_Robots", make_article_html("Blocked_By_Robots", []))

    # The other seeds from config.py, so a fresh start can begin
    for seed_title in ("Science", "Technology", "History", "Geography"):
        web.add(BASE + "/wiki/" + seed_title, make_article_html(seed_title, ["Statistics"]))

    return web
