"""Wildcard search: patterns are matched against the words of the documents, then ranked by their stems.

The index holds stems ("comput"), so a pattern matched against it misses what people mean:
``computer*`` finds no stem at all, and ``*ing`` finds only stems that kept their ending.
``build_index.py`` therefore also saves the vocabulary: every word as it is written (folded to
lowercase, without accents) and its stem. A pattern is matched against those words, and the stems
of the matching words are ranked like a normal query. Without a vocabulary the index terms are
used instead.
"""

import json
import re
from pathlib import Path

from ranking.ranking import rank_documents

DEFAULT_VOCABULARY_PATH = Path(__file__).resolve().parent.parent / "data" / "index" / "vocabulary.json"


def matching_terms(pattern, vocabulary):
    """Return vocabulary terms matching a case-insensitive ``*``/``?`` pattern."""
    pattern = (pattern or "").strip().lower()
    if not pattern or not re.fullmatch(r"[a-z0-9*?]+", pattern):
        return []
    expression = "^" + "".join(
        ".*" if char == "*" else "." if char == "?" else re.escape(char)
        for char in pattern
    ) + "$"
    matcher = re.compile(expression)
    return sorted(term for term in vocabulary if matcher.fullmatch(term))


def matching_stems(pattern, vocabulary):
    """The stems of the words that match, each once: ``{"computer": "comput", ...}`` -> ["comput", ...]."""
    return list(dict.fromkeys(vocabulary[word] for word in matching_terms(pattern, vocabulary)))


def load_vocabulary(path=None):
    """Load ``{word: stem}`` saved by build_index.py, or return None when there is none."""
    path = Path(path) if path else DEFAULT_VOCABULARY_PATH
    if not path.is_file():
        return None
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def wildcard_search(pattern, index=None, total_documents=None, vocabulary=None):
    """Expand one wildcard expression against the vocabulary and rank the documents."""
    if index is None:
        from indexing.inverted_index import load_index
        index = load_index()
    if vocabulary is None:
        vocabulary = load_vocabulary()
    if vocabulary is None:
        terms = matching_terms(pattern, index.keys())
    else:
        terms = [stem for stem in matching_stems(pattern, vocabulary) if stem in index]
    return rank_documents(terms, index, total_documents)
