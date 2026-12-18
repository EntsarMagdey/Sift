"""Normal search over the saved inverted index: documents with any query term, ranked."""

from ranking.ranking import rank_documents


def normal_search(query, index=None, total_documents=None):
    """Preprocess a query and rank documents containing any query term."""
    if index is None:
        from indexing.inverted_index import load_index
        index = load_index()
    from indexing.preprocessing import preprocess

    terms = preprocess(query)
    return rank_documents(terms, index, total_documents)
