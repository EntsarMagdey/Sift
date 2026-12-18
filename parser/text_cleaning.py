"""Remove what Wikipedia adds around an article before its text is indexed.

The HTML parser joins all text of a page with spaces. Two things in that text are not part of
the article and would distort the ranking:

- the "[ edit ]" link after every section heading: almost every document contained the word "edit";
- the closing sections (See also, Notes, References, External links ...), which are lists of
  titles, authors and identifiers and made up over a quarter of all text.

Section headings stay in the text. Each one is followed by SECTION_END instead of the edit link,
so a reader of the text can still tell where a section begins.
"""

import re

EDIT_LINK = "[ edit ]"
SECTION_END = "\u2029"  # Unicode paragraph separator: whitespace, never part of a word

CLOSING_SECTIONS = (
    "See also",
    "Notes and references",
    "Notes",
    "References",
    "Citations",
    "Footnotes",
    "Sources",
    "General sources",
    "Works cited",
    "Bibliography",
    "Further reading",
    "External links",
)

_CLOSING = re.compile(
    r"(?:^|(?<=\s))(?:" + "|".join(re.escape(name) for name in CLOSING_SECTIONS) + r")\s*" + re.escape(EDIT_LINK)
)
# Some pages were saved without edit links. There a closing heading is recognised by where it
# stands: after the end of a sentence, in the second half of the article, followed by a list
# entry or a reference mark, never by a colon ("See also: ...", a note inside the text).
_CLOSING_UNMARKED = re.compile(
    r"(?<=[.!?)\]\"”] )(?:" + "|".join(re.escape(name) for name in CLOSING_SECTIONS) + r") (?=[A-Z0-9↑^\"“])"
)
_EDIT = re.compile(r"\s*" + re.escape(EDIT_LINK) + r"\s*")


def _closing_run(text):
    """Where the closing sections at the end begin: no ordinary section may follow them.

    A name such as "Sources" or "Notes" can also head a section of the article itself.
    """
    closing = {match.end(): match.start() for match in _CLOSING.finditer(text)}
    start = None
    for link in reversed([match.end() for match in re.finditer(re.escape(EDIT_LINK), text)]):
        if link not in closing:
            break
        start = closing[link]
    return start


def clean_article_text(text):
    """Cut the closing sections and replace edit links with SECTION_END. Cleaning twice changes nothing."""
    if not isinstance(text, str):
        return ""
    if EDIT_LINK in text:
        cut = _closing_run(text)
    else:
        closing = _CLOSING_UNMARKED.search(text, len(text) // 2)
        cut = closing.start() if closing else None
    if cut is not None:
        text = text[:cut]
    return _EDIT.sub(SECTION_END, text).strip()
