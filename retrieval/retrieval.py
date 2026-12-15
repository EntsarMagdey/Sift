"""High-level search API used by the interface and other modules."""

from indexing.inverted_index import load_index
from retrieval.normal_search import normal_search
from retrieval.wildcard_search import wildcard_search


def retrieve_documents(query, search_type="normal", index=None, total_documents=None):
    """Search normally or by wildcard and return ranked result records."""
    if index is None:
        index = load_index()
    if search_type in ("wildcard", "Wildcard Search"):
        return wildcard_search(query, index, total_documents)
    if search_type not in ("normal", "Normal Search"):
        raise ValueError("search_type must be 'normal' or 'wildcard'")
    return normal_search(query, index, total_documents)


def search(query, search_type="normal", index=None, total_documents=None):
    """Alias for ``retrieve_documents``."""
    return retrieve_documents(query, search_type, index, total_documents)
