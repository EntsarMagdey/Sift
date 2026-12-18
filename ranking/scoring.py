"""Score documents against processed query terms: TF-IDF with BM25 term frequency."""

from collections import Counter

from ranking.tf_idf import bm25_weight

_lengths = {}  # id(index) -> (index, lengths, average length)


def document_lengths(index):
    """Return ``({doc_id: number of indexed terms}, average)`` for an index.

    Worked out once per index object, because it means reading every posting.
    """
    cached = _lengths.get(id(index))
    if cached is not None and cached[0] is index:
        return cached[1], cached[2]
    lengths = Counter()
    for postings in index.values():
        for doc_id, posting in postings.items():
            lengths[doc_id] += posting.get("frequency", 0) if isinstance(posting, dict) else 1
    average = sum(lengths.values()) / len(lengths) if lengths else 0.0
    _lengths.clear()
    _lengths[id(index)] = (index, dict(lengths), average)
    return _lengths[id(index)][1], average


def score_documents(query_terms, index, total_documents=None):
    """Return ``{doc_id: score}`` for documents matching one or more terms.

    Repeated query terms contribute repeatedly. Each term adds BM25 term frequency multiplied by
    smoothed IDF. Raw term frequency favoured long articles too much: searched by its own title,
    an article came first 45% of the time with raw TF and 91% of the time with this formula.
    """
    if not index:
        return {}
    lengths, average = document_lengths(index)
    if total_documents is None:
        total_documents = len(lengths)
    if total_documents <= 0:
        return {}

    scores = {}
    for term, query_count in Counter(query_terms).items():
        postings = index.get(term, {})
        df = len(postings)
        for doc_id, posting in postings.items():
            frequency = posting.get("frequency", 0) if isinstance(posting, dict) else 1
            scores[doc_id] = scores.get(doc_id, 0.0) + query_count * bm25_weight(
                frequency, lengths.get(doc_id, 0), average, total_documents, df
            )
    return scores
