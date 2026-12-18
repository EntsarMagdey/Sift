"""Turn a typed query into groups of index terms.

Every distinct word or wildcard pattern of the query becomes one group. The interface gives
each group its own colour, so the same grouping is used for scores, strips and highlights.
"""

import re
from dataclasses import dataclass, field

from app.core.cache import shared_cache
from app.services.collection import Collection
from indexing.preprocessing import case_folding, fold_letters, remove_punctuation, stemming
from indexing.tokenizer import BASE, LATIN, tokenize

# A piece is a run of letters, digits and, in wildcard mode, wildcard signs. \w also covers letters
# the project's tokenizer does not support (Greek, Cyrillic ...), so those words are reported, not lost.
WORD_PIECE = re.compile(r"\w+")
PATTERN_PIECE = re.compile(r"[\w*?]+")


class InvalidPatternError(Exception):
    """A wildcard search whose text is not a usable pattern."""


@dataclass
class Group:
    label: str
    kind: str  # "word" or "pattern"
    stems: list[str]
    count: int = 1
    suggestions: list[str] = field(default_factory=list)


@dataclass
class Token:
    text: str
    start: int
    end: int
    status: str  # "term", "stopword" or "unsupported"
    group: int | None = None


@dataclass(eq=False)
class Analysis:
    tokens: list[Token]
    groups: list[Group]
    words: dict[str, int] = field(default_factory=dict)  # every spelling that counts -> group number

    def terms(self) -> list[str]:
        """The flat term list the ranking module expects; repeated words count repeatedly."""
        return [stem for group in self.groups for stem in group.stems * group.count]


def check_pattern(text: str) -> None:
    """Explain what is wrong with a wildcard search, or return quietly."""
    patterns = [piece for piece in PATTERN_PIECE.findall(text) if "*" in piece or "?" in piece]
    if not patterns:
        raise InvalidPatternError("A wildcard search needs * (any letters) or ? (exactly one letter), as in comput* or te?t.")
    for pattern in patterns:
        # Letters the index lacks first: λ* would match nothing, not every word.
        if not re.fullmatch(rf"[{LATIN}*?]+", pattern):
            raise InvalidPatternError(f"{pattern} has letters the index doesn't hold. Use Latin letters, digits, * and ?.")
        if not re.search(rf"[{BASE}]", pattern):
            raise InvalidPatternError(f"{pattern} would match every word. Add at least one letter.")


def analyse_checked(query: str, wildcard: bool, collection: Collection) -> Analysis:
    """analyse, after the same pattern check a wildcard search gets, so a pattern that a search
    refuses (such as * alone) is refused when a document or a score is asked for with it too."""
    if wildcard and query.strip():
        check_pattern(query)
    return analyse(query, wildcard, collection)


@shared_cache(maxsize=32)  # opening a result or turning a page reads the same query again
def analyse(query: str, wildcard: bool, collection: Collection) -> Analysis:
    tokens: list[Token] = []
    groups: list[Group] = []
    owner: dict[str, int] = {}  # stem or pattern -> group number

    def add_group(key: str, group: Group) -> int:
        groups.append(group)
        number = len(groups) - 1
        for name in (key, *group.stems):
            owner.setdefault(name, number)
        return number

    def add_word(text: str, start: int, end: int) -> None:
        words = case_folding(remove_punctuation(tokenize(text)))
        if not words:
            tokens.append(Token(text, start, end, "unsupported"))
        for word in words:
            if word in collection.stop_words:
                tokens.append(Token(text, start, end, "stopword"))
                continue
            stem = stemming([word])[0]
            if stem in owner:
                number = owner[stem]
                if groups[number].kind == "word":
                    groups[number].count += 1
            elif stem in collection.index:
                number = add_group(stem, Group(text, "word", [stem]))
            else:
                number = add_group(stem, Group(text, "word", [], suggestions=collection.suggest(word)))
            tokens.append(Token(text, start, end, "term", number))

    def add_pattern(text: str, start: int, end: int) -> None:
        # The project's own matcher decides what fits; it is given the original words, not their stems.
        pattern = fold_letters(text)
        if pattern not in owner:
            stems = collection.stems_matching(pattern)
            add_group(pattern, Group(text, "pattern", [stem for stem in stems if stem not in owner]))
        tokens.append(Token(text, start, end, "term", owner[pattern]))

    for match in (PATTERN_PIECE if wildcard else WORD_PIECE).finditer(query):
        text = match.group()
        if "*" in text or "?" in text:
            add_pattern(text, match.start(), match.end())
        else:
            add_word(text, match.start(), match.end())

    words = {
        spelling: number
        for number, group in enumerate(groups)
        for stem in group.stems
        for word in collection.words_by_stem.get(stem, ())
        for spelling in (word, *collection.spellings.get(word, ()))
    }
    return Analysis(tokens, groups, words)
