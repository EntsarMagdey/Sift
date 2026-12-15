"""Public ranking API."""

from ranking.scoring import score_documents


def rank_documents(query_terms, index, total_documents=None):
    """Return matching documents sorted by score, then by stable document ID."""
    scores = score_documents(query_terms, index, total_documents)
    return sorted(
        ({"doc_id": doc_id, "score": score} for doc_id, score in scores.items()),
        key=lambda result: (-result["score"], str(result["doc_id"])),
    )


def rank(query_terms, index, total_documents=None):
    """Alias for ``rank_documents``."""
    return rank_documents(query_terms, index, total_documents)
