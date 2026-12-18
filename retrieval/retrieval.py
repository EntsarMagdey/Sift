"""High-level search API used by the interface and other modules."""

from indexing.inverted_index import load_index
from retrieval.normal_search import normal_search
from retrieval.wildcard_search import wildcard_search


def retrieve_documents(query, search_type="normal", index=None, total_documents=None, vocabulary=None):
    """Search normally or by wildcard and return ranked result records.

    ``vocabulary`` is only used by wildcard search; see wildcard_search.py.
    """
    if index is None:
        index = load_index()
    if search_type in ("wildcard", "Wildcard Search"):
        return wildcard_search(query, index, total_documents, vocabulary)
    if search_type not in ("normal", "Normal Search"):
        raise ValueError("search_type must be 'normal' or 'wildcard'")
    return normal_search(query, index, total_documents)


def search(query, search_type="normal", index=None, total_documents=None, vocabulary=None):
    """Alias for ``retrieve_documents``."""
    return retrieve_documents(query, search_type, index, total_documents, vocabulary)
