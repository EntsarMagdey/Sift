"""Locate query words in a document's text and cut that text up for display."""

import re
from collections import Counter
from typing import NamedTuple

from app.core.cache import shared_cache
from app.services.collection import Document
from app.services.query_service import Analysis
from indexing.tokenizer import TOKEN
from parser.text_cleaning import SECTION_END

# indexing.tokenizer.tokenize returns the words but not where they are; its pattern does.
WORD = TOKEN

STRIP_BINS = 480
MAX_NAMED_WORDS = 150
MAX_HEADING = 80
PARAGRAPH_LENGTH = 520

SENTENCE_END = re.compile(r"(?:[a-z]{2}|[)\]0-9%]) ?[.!?][\"”]? (?=[A-Z\"“(])")
CLOSING_HEADINGS = re.compile(
    r"(See also|References|External links|Further reading|Notes and references|Notes|Bibliography|"
    r"Sources|Citations|Footnotes|General sources|Works cited)$"
)


class Mark(NamedTuple):
    group: int
    start: int
    end: int


@shared_cache(maxsize=64)
def _marks(document: Document, analysis: Analysis) -> list[Mark]:
    groups = analysis.words
    if not groups:
        return []
    # A few words are found fastest by name; for a broad pattern it is quicker to look at every word.
    finder = WORD
    if len(groups) <= MAX_NAMED_WORDS:
        names = "|".join(re.escape(word) for word in sorted(groups, key=len, reverse=True))
        finder = re.compile(rf"(?<![^\W_])(?:{names})(?![^\W_])", re.IGNORECASE)
    marks = []
    for match in finder.finditer(document.content):
        group = groups.get(match.group().lower())
        if group is not None:
            marks.append(Mark(group, *match.span()))
    return marks


def find_marks(document: Document, analysis: Analysis) -> list[Mark]:
    """Where the words of the query stand in the text. Treat the list as read-only; it is shared."""
    return _marks(document, analysis)


def matched_words(document: Document, marks: list[Mark]) -> list[dict]:
    """The spellings that were found in the document, the most frequent first."""
    counts = Counter((document.content[mark.start : mark.end].lower(), mark.group) for mark in marks)
    return [{"word": word, "group": group, "count": count} for (word, group), count in counts.most_common()]


def _bin(mark: Mark, document: Document) -> int:
    return mark.start * STRIP_BINS // len(document.content)


def strip(marks: list[Mark], document: Document) -> list[list[int]]:
    """[group, bin, count] triples: where each group occurs along the document."""
    counts: dict[tuple[int, int], int] = {}
    for mark in marks:
        key = (mark.group, _bin(mark, document))
        counts[key] = counts.get(key, 0) + 1
    return [[group, position, count] for (group, position), count in sorted(counts.items())]


def tidy(text: str) -> str:
    """Undo the spaces the HTML parser puts around links. Section ends become plain spaces."""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r" ([,.;:!?)\]}”])", r"\1", text)
    text = re.sub(r"([(\[{“]) ", r"\1", text)
    return re.sub(r" ([’'])(?=s\b)", r"\1", text)


def segments(content: str, start: int, end: int, marks: list[Mark], first: int = 0) -> list[dict]:
    """Split content[start:end] into plain and highlighted runs. ``marks`` lie inside the range."""
    runs = []
    cursor = start
    for number, mark in enumerate(marks, first):
        if mark.start > cursor:
            runs.append({"text": tidy(content[cursor : mark.start])})
        runs.append({"text": content[mark.start : mark.end], "group": mark.group, "mark": number})
        cursor = mark.end
    if cursor < end:
        runs.append({"text": tidy(content[cursor:end])})
    runs = [run for run in runs if run["text"]]
    if runs:
        runs[0]["text"] = runs[0]["text"].lstrip(" ,.;:)]") or runs[0]["text"]
        runs[-1]["text"] = runs[-1]["text"].rstrip() or runs[-1]["text"]
    return runs


def _window(content: str, start: int, end: int) -> tuple[int, int]:
    """Grow a range outwards to the nearest spaces, so no word is cut in half."""
    start, end = max(0, start), min(len(content), end)
    while start > 0 and not content[start - 1].isspace():
        start -= 1
    while end < len(content) and not content[end].isspace():
        end += 1
    return start, max(start, end)


def context(content: str, marks: list[Mark], number: int, before: int = 110, after: int = 170) -> list[dict]:
    """The text around one mark, with every other mark in view highlighted too."""
    target = marks[number]
    start, end = _window(content, target.start - before, target.end + after)
    # Begin with the sentence when it starts nearby, otherwise show that the text was cut.
    sentence = None
    for match in SENTENCE_END.finditer(content, max(0, target.start - before - 60), target.start + 1):
        if match.end() <= target.start:
            sentence = match.end()
    if sentence is not None:
        start = sentence
    inside = [mark for mark in marks if mark.start >= start and mark.end <= end]
    runs = segments(content, start, end, inside)
    if sentence is None and start > 0:
        runs.insert(0, {"text": "… "})
    return runs


def best_snippet(content: str, marks: list[Mark], size: int = 220) -> list[dict]:
    """The passage that covers the most different query words, then the most occurrences."""
    if not marks:
        start, end = _window(content, 0, 280)
        return segments(content, start, end, [])
    best, best_score, after = 0, (-1, -1), 0  # marks[first:after] fit into the passage
    inside: Counter = Counter()
    for first, mark in enumerate(marks):
        while after < len(marks) and (after <= first or marks[after].end <= mark.start + size):
            inside[marks[after].group] += 1
            after += 1
        score = (len(inside), min(after - first, 6))
        if score > best_score:
            best, best_score = first, score
        inside[mark.group] -= 1
        if not inside[mark.group]:
            del inside[mark.group]
    return context(content, marks, best, before=90, after=size)


def opening(document: Document, marks: list[Mark], size: int = 420) -> list[dict]:
    """How the article begins, without the notes for other meanings that Wikipedia puts first."""
    content = document.content
    title = document.title.split(" (")[0]
    name = rf"{re.escape(title[:1])}(?i:{re.escape(title[1:])})"
    defined = re.search(
        rf"\b(?:(?:This|The|An?) (?i:{re.escape(title)})|{name})\b"
        r"(?:(?!disambiguation|redirects|[.;]).){0,160}?\b(?:is|are|was|were|refers|describes|covers|began)\b",
        content[:3000],
    )
    start = defined.start() if defined else 0
    start, end = _window(content, start, start + size)
    inside = [mark for mark in marks if mark.start >= start and mark.end <= end]
    return segments(content, start, end, inside)


def peeks(document: Document, marks: list[Mark]) -> list[dict]:
    """One passage per occupied place on the strip, for reading along while hovering it."""
    seen = set()
    result = []
    for number, mark in enumerate(marks):
        position = _bin(mark, document)
        if (mark.group, position) in seen:
            continue
        seen.add((mark.group, position))
        result.append(
            {
                "mark": number,
                "group": mark.group,
                "bin": position,
                "segments": context(document.content, marks, number),
            }
        )
    return result


def _heading_start(content: str, floor: int, marker: int) -> int | None:
    """Where the section title in front of a section end begins, or None if that is unclear."""
    title_end = len(content[:marker].rstrip())
    search_from = max(floor, title_end - MAX_HEADING - 6)
    ends = list(SENTENCE_END.finditer(content, search_from, title_end))
    if ends:
        start = ends[-1].end()
    elif search_from == floor:
        start = floor
    else:
        closing = CLOSING_HEADINGS.search(content, search_from, title_end)
        return closing.start() if closing else None
    closing = CLOSING_HEADINGS.search(content, start, title_end)
    if closing:
        start = closing.start()
    title = content[start:title_end].strip()
    if not title or len(title) > MAX_HEADING or not (title[0].isupper() or title[0].isdigit()):
        return None
    return start


def sections(document: Document, marks: list[Mark]) -> list[dict]:
    """Rebuild headings and paragraphs from the flat text the parser stored. Every heading ends with SECTION_END."""
    content = document.content
    # (heading text, where the heading stands, where the section's text begins and ends)
    blocks: list[tuple[str | None, tuple[int, int] | None, int, int]] = []
    heading, span, floor = None, None, 0
    marker = content.find(SECTION_END)
    while marker != -1:
        start = _heading_start(content, floor, marker)
        blocks.append((heading, span, floor, marker if start is None else start))
        heading = None if start is None else tidy(content[start:marker]).strip()
        span = None if start is None else (start, marker)
        floor = marker + len(SECTION_END)
        marker = content.find(SECTION_END, floor)
    blocks.append((heading, span, floor, len(content)))

    result = []
    cursor = 0  # next mark to place
    for title, span, start, end in blocks:
        # A heading's words are marked like the rest, so every counted occurrence can be stepped to.
        first = cursor
        while cursor < len(marks) and marks[cursor].start < start:
            cursor += 1
        heading_runs = None
        if span is not None:
            inside = [(number, mark) for number, mark in enumerate(marks[first:cursor], first) if mark.start >= span[0]]
            if inside:
                heading_runs = segments(content, span[0], span[1], [mark for _, mark in inside], inside[0][0])
        paragraphs = []
        breaks, last = [], start
        for match in SENTENCE_END.finditer(content, start, end):
            if match.end() - last >= PARAGRAPH_LENGTH and end - match.end() > 120:
                breaks.append(match.end())
                last = match.end()
        for left, right in zip([start, *breaks], [*breaks, end]):
            first = cursor
            while cursor < len(marks) and marks[cursor].end <= right:
                cursor += 1
            runs = segments(content, left, right, marks[first:cursor], first)
            if any(run["text"].strip() for run in runs):
                paragraphs.append(runs)
        if title or paragraphs:
            if not title and result:
                result[-1]["paragraphs"].extend(paragraphs)
            else:
                section = {"heading": title, "paragraphs": paragraphs}
                if heading_runs:
                    section["heading_runs"] = heading_runs
                result.append(section)
    return result
