"""
url_tools.py  -  everything about URLs:
  normalize_url : make different spellings of the same URL look identical
  is_valid_url  : decide if a URL is an English-Wikipedia ARTICLE we may visit
  extract_links : pull clean, valid article links out of a downloaded page

normalize_url and is_valid_url come from your own practice files
(wiki_normalization_practice.py and wikipedia_practice.py).
"""

from urllib.parse import urljoin, urlparse, urlunparse, quote, unquote
from bs4 import BeautifulSoup

from crawler import config


def normalize_url(url):
    """Return the clean form of a Wikipedia article URL, or None if it is not one."""
    try:
        parsed_url = urlparse(url)

        if parsed_url.scheme != config.ALLOWED_SCHEME:
            return None

        if parsed_url.hostname != config.ALLOWED_DOMAIN:
            return None

        if parsed_url.username is not None or parsed_url.password is not None:
            return None

        if parsed_url.port not in (None, 443):
            return None

        if not parsed_url.path.startswith("/wiki/"):
            return None

        # Any query (?action=edit, ?oldid=...) or ;params means: not a plain article link
        if parsed_url.query or parsed_url.params:
            return None

        # Decode %20 / %3A ... then rebuild the title in ONE standard way
        title = unquote(parsed_url.path[6:])
        title = title.replace(" ", "_")
        if any(part in (".", "..") for part in title.split("/")) or "\\" in title or any(ord(c) < 32 for c in title):
            return None

        if not title.strip("_"):
            return None

        title = quote(title, safe="():/")

        # Fragment (#History) is dropped because we pass "" at the end
        return urlunparse(("https", config.ALLOWED_DOMAIN, "/wiki/" + title, "", "", ""))

    except ValueError:
        return None


def is_valid_url(url):
    """True only for English Wikipedia article URLs (not User:, Talk:, Category: ...)."""
    try:
        if normalize_url(url) is None:
            return False
        parsed_url = urlparse(url)

        if parsed_url.scheme != config.ALLOWED_SCHEME:
            return False

        if parsed_url.hostname != config.ALLOWED_DOMAIN:
            return False

        if parsed_url.port not in (None, 443):
            return False

        if not parsed_url.path.startswith("/wiki/"):
            return False

        title = unquote(parsed_url.path[6:])
        normalized_title = title.replace("_", " ").strip().lower()

        if not normalized_title:
            return False

        if normalized_title == "main page":
            return False

        if normalized_title.startswith(config.BLOCKED_NAMESPACES):
            return False

        return True

    except ValueError:
        return False


def extract_links(html_text, page_url):
    """
    Find all article links inside the page content.
    Returns a list of normalized + valid URLs without repeats.
    """
    soup = BeautifulSoup(html_text, "html.parser")

    # Only look inside the article body so we skip menus, sidebars and footers.
    # If the page has no such block we fall back to the whole page.
    content = soup.find(id="mw-content-text")
    if content is None:
        content = soup

    clean_links = []
    already_seen = set()
    own_url = normalize_url(page_url)      # links back to the same page are useless

    for tag in content.find_all("a", href=True):
        href = tag.get("href")

        try:
            full_url = urljoin(page_url, href)   # "/wiki/X" -> full URL
        except ValueError:
            continue

        normalized = normalize_url(full_url)

        if normalized is None:
            continue

        if not is_valid_url(normalized):
            continue

        if normalized == own_url:
            continue

        if normalized in already_seen:
            continue

        already_seen.add(normalized)
        clean_links.append(normalized)

    return clean_links
