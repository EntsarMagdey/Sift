"""TF, IDF, and TF-IDF helpers for the project's inverted index."""

import math


def term_frequency(frequency, document_length=None):
    """Return raw TF by default, or length-normalized TF when length is given."""
    frequency = max(0, int(frequency))
    if document_length is None:
        return float(frequency)
    if document_length <= 0:
        return 0.0
    return frequency / document_length


def inverse_document_frequency(total_documents, document_frequency):
    """Compute smoothed IDF, avoiding zero values for terms in every document."""
    if total_documents <= 0 or document_frequency <= 0:
        return 0.0
    return math.log((total_documents + 1) / (document_frequency + 1)) + 1.0


def tf_idf(frequency, total_documents, document_frequency, document_length=None):
    """Return a term's TF-IDF weight."""
    return term_frequency(frequency, document_length) * inverse_document_frequency(
        total_documents, document_frequency
    )


# Short aliases are convenient for callers and match common IR notation.
tf = term_frequency
idf = inverse_document_frequency
