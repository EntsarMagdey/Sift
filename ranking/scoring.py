"""Score documents against processed query terms using TF-IDF."""

from collections import Counter

from ranking.tf_idf import tf_idf


def score_documents(query_terms, index, total_documents=None):
    """Return ``{doc_id: score}`` for documents matching one or more terms.

    Repeated query terms contribute repeatedly. Scores use raw TF and smoothed
    IDF; this keeps the formula simple and stable for small collections.
    """
    if not index:
        return {}
    if total_documents is None:
        total_documents = len({doc for postings in index.values() for doc in postings})
    if total_documents <= 0:
        return {}

    scores = {}
    for term, query_count in Counter(query_terms).items():
        postings = index.get(term, {})
        df = len(postings)
        for doc_id, posting in postings.items():
            frequency = posting.get("frequency", 0) if isinstance(posting, dict) else 1
            scores[doc_id] = scores.get(doc_id, 0.0) + query_count * tf_idf(
                frequency, total_documents, df
            )
    return scores
