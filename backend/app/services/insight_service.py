"""Looks inside the engine: how one score is made up, and what the index holds for one word."""

from functools import lru_cache

import numpy as np

from app.services.collection import Collection
from app.services.query_service import analyse_checked
from app.services.search_service import NotFoundError
from indexing.preprocessing import case_folding, remove_punctuation, stemming
from indexing.tokenizer import tokenize
from ranking.scoring import document_lengths
from ranking.tf_idf import B, K1, inverse_document_frequency, saturated_term_frequency

TERMS_SHOWN = 12  # per query word; a pattern such as *ing may stand for hundreds of terms
POSTINGS_SHOWN = 12
POSITIONS_SHOWN = 400


def _display_word(stem: str, collection: Collection) -> str:
    """The most common word the reader knows for an index stem."""
    words = collection.words_by_stem.get(stem)
    return words[0] if words else stem


def score_breakdown(doc_id: int, query: str, wildcard: bool, collection: Collection) -> dict:
    """Every number that goes into the document's score, term by term, in the order of the formula.

    It recomputes the score from the index with ranking.tf_idf, the same functions the ranking uses,
    so the total equals the score in the result list.
    """
    document = collection.documents.get(doc_id)
    if document is None:
        raise NotFoundError(f"There is no document {doc_id} in this collection.")
    analysis = analyse_checked(query, wildcard, collection)
    lengths, average = document_lengths(collection.index)
    length = lengths.get(doc_id, 0)
    total_documents = len(collection.documents)
    norm = 1 - B + B * length / average if average else 0.0

    groups = []
    for number, group in enumerate(analysis.groups):
        terms = []
        for stem in dict.fromkeys(group.stems):
            postings = collection.index.get(stem, {})
            posting = postings.get(doc_id)
            if not posting:
                continue
            tf = posting["frequency"]
            df = len(postings)
            idf = inverse_document_frequency(total_documents, df)
            saturated = float(saturated_term_frequency(tf, length, average))
            terms.append(
                {
                    "stem": stem,
                    "word": _display_word(stem, collection),
                    "tf": tf,
                    "df": df,
                    "idf": idf,
                    "saturated": saturated,
                    "repeats": group.count,
                    "weight": group.count * saturated * idf,
                }
            )
        if not terms:
            continue
        terms.sort(key=lambda term: -term["weight"])
        hidden = terms[TERMS_SHOWN:]
        groups.append(
            {
                "group": number,
                "label": group.label,
                "kind": group.kind,
                "score": sum(term["weight"] for term in terms),
                "terms": terms[:TERMS_SHOWN],
                "hidden_terms": len(hidden),
                "hidden_score": sum(term["weight"] for term in hidden),
            }
        )

    return {
        "doc_id": doc_id,
        "title": document.title,
        "total_documents": total_documents,
        "words": document.length,
        "length": length,
        "average_length": average,
        "k1": K1,
        "b": B,
        "norm": norm,
        "score": sum(group["score"] for group in groups),
        "groups": groups,
    }


@lru_cache(maxsize=4)
def _frequencies(collection: Collection) -> np.ndarray:
    """The document frequency of every index term, lowest first."""
    return np.sort(np.fromiter((len(postings) for postings in collection.index.values()), np.int64))


def _bucket(tf: int) -> int:
    return 0 if tf == 1 else 1 if tf <= 3 else 2 if tf <= 9 else 3 if tf <= 29 else 4


BUCKETS = ["1", "2–3", "4–9", "10–29", "30+"]


def term_detail(text: str, collection: Collection) -> dict:
    """What the inverted index holds for one word: its stem, how rare it is and where it occurs."""
    words = case_folding(remove_punctuation(tokenize(text)))
    if not words:
        return {"text": text, "state": "empty"}
    word = words[0]
    if word in collection.stop_words:
        return {"text": text, "word": word, "state": "stopword"}
    stem = stemming([word])[0]
    postings = collection.index.get(stem)
    if not postings:
        return {"text": text, "word": word, "stem": stem, "state": "missing", "suggestions": collection.suggest(word)}

    total_documents = len(collection.documents)
    lengths, average = document_lengths(collection.index)
    df = len(postings)
    idf = inverse_document_frequency(total_documents, df)
    frequencies = _frequencies(collection)
    # The share of index terms found in fewer documents than this one: near 1 means common. Terms with
    # as many documents are not counted, so a word found in one article is commoner than none.
    commoner_than = float(np.searchsorted(frequencies, df, side="left") / len(frequencies))

    spread = [0] * len(BUCKETS)
    for posting in postings.values():
        spread[_bucket(posting["frequency"])] += 1

    rows = []
    for doc_id, posting in postings.items():
        document = collection.documents.get(doc_id)
        if document is None:
            continue
        tf = posting["frequency"]
        length = lengths.get(doc_id, 0)
        rows.append((tf, doc_id, document, length))
    rows.sort(key=lambda row: (-row[0], row[1]))
    shown = []
    for tf, doc_id, document, length in rows[:POSTINGS_SHOWN]:
        positions = posting_positions(postings[doc_id])
        shown.append(
            {
                "doc_id": doc_id,
                "title": document.title,
                "tf": tf,
                "length": length,
                "weight": float(saturated_term_frequency(tf, length, average)) * idf,
                "positions": positions[:POSITIONS_SHOWN],
                # Positions count every token of the article, stop words included.
                "span": max(document.length, (positions[-1] + 1) if positions else 1),
            }
        )

    return {
        "text": text,
        "word": word,
        "stem": stem,
        "state": "found",
        "spellings": collection.words_by_stem.get(stem, [])[:12],
        "documents": df,
        "total_documents": total_documents,
        "occurrences": sum(posting["frequency"] for posting in postings.values()),
        "idf": idf,
        "commoner_than": commoner_than,
        "spread": [{"label": label, "documents": count} for label, count in zip(BUCKETS, spread)],
        "postings": shown,
    }


def posting_positions(posting: dict) -> list[int]:
    return sorted(posting.get("positions") or [])
