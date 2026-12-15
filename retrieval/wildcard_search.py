"""Wildcard expansion for terms in the processed index vocabulary."""

import re

from ranking.ranking import rank_documents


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


def wildcard_search(pattern, index=None, total_documents=None):
    """Expand one wildcard expression against the index vocabulary and rank hits."""
    if index is None:
        from indexing.inverted_index import load_index
        index = load_index()
    terms = matching_terms(pattern, index.keys())
    return rank_documents(terms, index, total_documents)
