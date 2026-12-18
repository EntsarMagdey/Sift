"""TF, IDF, and TF-IDF helpers for the project's inverted index."""

import math

# BM25 settings: how quickly repeating a word stops adding to the score (K1), and how much the
# length of a document counts (B, from 0 = not at all to 1 = fully). These are the usual values.
K1 = 1.2
B = 0.75


def term_frequency(frequency, document_length=None):
    """Return raw TF by default, or length-normalized TF when length is given."""
    frequency = max(0, int(frequency))
    if document_length is None:
        return float(frequency)
    if document_length <= 0:
        return 0.0
    return frequency / document_length


def saturated_term_frequency(frequency, document_length, average_length):
    """BM25 term frequency: grows ever more slowly with repetition and is lower in long documents.

    A word found 10 times does not make a document 10 times as relevant as a word found once, and
    a long article contains every word more often than a short one. Raw TF ignores both, so long
    articles used to come first. Also works on numpy arrays.
    """
    if average_length <= 0:
        return frequency * 0.0
    length = 1 - B + B * document_length / average_length
    return frequency * (K1 + 1) / (frequency + K1 * length)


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


def bm25_weight(frequency, document_length, average_length, total_documents, document_frequency):
    """A term's weight in one document: saturated TF multiplied by the same smoothed IDF."""
    return saturated_term_frequency(frequency, document_length, average_length) * inverse_document_frequency(
        total_documents, document_frequency
    )


# Short aliases are convenient for callers and match common IR notation.
tf = term_frequency
idf = inverse_document_frequency
