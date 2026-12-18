import threading
import time
from dataclasses import asdict

from app.core.cache import shared_cache
from app.services import text_service
from app.services.collection import Collection, Document
from app.services.query_service import Analysis, analyse, analyse_checked, check_pattern
from indexing.preprocessing import case_folding, remove_punctuation, stemming
from indexing.tokenizer import tokenize
from ranking.tf_idf import inverse_document_frequency

WORDS_SHOWN = 12
MATCHED_TERMS_SHOWN = 120


class NotFoundError(Exception):
    pass


class SearchLog:
    """Counts the searches answered since the server started."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.queries = 0
        self.seconds = 0.0

    def add(self, seconds: float) -> None:
        with self._lock:
            self.queries += 1
            self.seconds += seconds

    @property
    def average(self) -> float | None:
        return self.seconds / self.queries if self.queries else None


log = SearchLog()


@shared_cache(maxsize=32)
def _groups(query: str, wildcard: bool, collection: Collection) -> list[dict]:
    analysis = analyse(query, wildcard, collection)
    groups = []
    for group in analysis.groups:
        hits, _ = collection.tally(tuple(group.stems))
        words = sorted(
            (word for stem in group.stems for word in collection.words_by_stem.get(stem, ())),
            key=lambda word: (-collection.word_documents[word], word),
        )
        groups.append(
            {
                "label": group.label,
                "kind": group.kind,
                "documents": int((hits > 0).sum()),
                "words": words[: MATCHED_TERMS_SHOWN if group.kind == "pattern" else WORDS_SHOWN],
                "word_count": len(words),
                "suggestions": group.suggestions,
            }
        )
    return groups


def _parts(doc_id: int, analysis: Analysis, collection: Collection) -> list[dict]:
    """How much each query word adds to the document's score. The parts add up to the score."""
    column = collection.column[doc_id]
    parts = []
    for number, group in enumerate(analysis.groups):
        hits, scores = collection.tally(tuple(group.stems))
        if hits[column]:
            parts.append({"group": number, "hits": int(hits[column]), "score": group.count * float(scores[column])})
    return parts


@shared_cache(maxsize=64)
def _ordered(collection: Collection, terms: tuple[str, ...], sort: str) -> list[tuple[int, dict]]:
    """(rank, row) pairs. The rank always comes from relevance, whatever the order on screen."""
    rows = [
        (rank, row) for rank, row in enumerate(collection.rank(terms), start=1) if row["doc_id"] in collection.documents
    ]
    document = lambda item: collection.documents[item[1]["doc_id"]]
    if sort == "title":
        rows.sort(key=lambda item: document(item).title.casefold())
    elif sort == "shortest":
        rows.sort(key=lambda item: document(item).length)
    elif sort == "longest":
        rows.sort(key=lambda item: -document(item).length)
    return rows


def search(query: str, wildcard: bool, page: int, page_size: int, sort: str, collection: Collection) -> dict:
    started = time.perf_counter()
    if wildcard:
        check_pattern(query)
    analysis = analyse(query, wildcard, collection)
    rows = _ordered(collection, tuple(analysis.terms()), sort)
    first = (page - 1) * page_size

    results = []
    for rank, row in rows[first : first + page_size]:
        document = collection.documents[row["doc_id"]]
        marks = text_service.find_marks(document, analysis)
        passage = text_service.best_snippet(document.content, marks)
        results.append(
            {
                "rank": rank,
                "doc_id": document.doc_id,
                "title": document.title,
                "url": document.url,
                "length": document.length,
                "score": row["score"],
                "snippet": "".join(run["text"] for run in passage),
                "passage": passage,
                "opening": text_service.opening(document, marks),
                "parts": _parts(document.doc_id, analysis, collection),
                "strip": text_service.strip(marks, document),
            }
        )

    groups = _groups(query, wildcard, collection)
    seconds = time.perf_counter() - started
    if page == 1 and sort == "relevance":  # turning a page or sorting is not another search
        log.add(seconds)
    return {
        "query": query,
        "mode": "wildcard" if wildcard else "normal",
        "total_results": len(rows),
        "search_time": seconds,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-len(rows) // page_size),
        "sort": sort,
        "matched_terms": [word for group in groups if group["kind"] == "pattern" for word in group["words"]],
        "tokens": [asdict(token) for token in analysis.tokens],
        "groups": groups,
        "results": results,
    }


def _document(doc_id: int, collection: Collection) -> Document:
    document = collection.documents.get(doc_id)
    if document is None:
        raise NotFoundError(f"There is no document {doc_id} in this collection.")
    return document


def read_document(doc_id: int, query: str, wildcard: bool, collection: Collection) -> dict:
    document = _document(doc_id, collection)
    analysis = analyse_checked(query, wildcard, collection)
    marks = text_service.find_marks(document, analysis)
    parts = _parts(doc_id, analysis, collection)
    return {
        "doc_id": document.doc_id,
        "title": document.title,
        "url": document.url,
        "length": document.length,
        "score": sum(part["score"] for part in parts) if parts else None,
        "parts": parts,
        "matched_words": text_service.matched_words(document, marks),
        "tokens": [asdict(token) for token in analysis.tokens],
        "groups": _groups(query, wildcard, collection),
        "opening": text_service.opening(document, marks),
        "sections": text_service.sections(document, marks),
    }


def passages(doc_id: int, query: str, wildcard: bool, collection: Collection) -> dict:
    document = _document(doc_id, collection)
    marks = text_service.find_marks(document, analyse_checked(query, wildcard, collection))
    return {"items": text_service.peeks(document, marks)}


def explain(text: str, collection: Collection) -> dict:
    """Run a sentence through the project's preprocessing and keep the result of every step."""
    tokens = tokenize(text)
    folded = case_folding(remove_punctuation(tokens))
    # The stop words of indexing.preprocessing.remove_stop_words, kept with the collection.
    kept = [word for word in folded if word not in collection.stop_words]
    terms = []
    for word, stem in zip(kept, stemming(kept)):
        df = collection.document_frequency(stem)
        terms.append(
            {
                "word": word,
                "stem": stem,
                "documents": df,
                "occurrences": collection.occurrences(stem),
                "idf": inverse_document_frequency(len(collection.documents), df),
            }
        )
    return {"tokens": tokens, "folded": folded, "kept": kept, "terms": terms}
