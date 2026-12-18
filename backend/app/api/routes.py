"""The contract between the React interface and the search engine."""

from contextlib import nullcontext
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.core.config import API_VERSION
from app.schemas.search import (
    Archive,
    DirectoryPage,
    DocumentResponse,
    Explanation,
    Mode,
    PassagesResponse,
    Preview,
    ScoreBreakdown,
    SearchRequest,
    SearchResponse,
    Stats,
    TermDetail,
    WildcardRequest,
)
from app.services import archive_service, insight_service, search_service
from app.services.collection import Collection, store

router = APIRouter(prefix="/api")

EXAMPLES = ["machine learning", "ancient egypt", "black hole", "computer science"]

# A pattern such as *e* keeps Python busy for a second or two. Patterns take turns, so that several of
# them together don't slow down everybody's normal searches.
_patterns = Lock()


def _turn(mode: Mode):
    return _patterns if mode == "wildcard" else nullcontext()


QueryText = Annotated[str, Query(max_length=200, description="Search whose words are marked in the text")]


def _usable_examples(collection: Collection) -> list[str]:
    """Only suggest searches whose words exist in the loaded collection."""
    return [example for example in EXAMPLES if all(word in collection.words for word in example.split())][:3]


@router.get("/stats", response_model=Stats, tags=["system"])
def stats():
    """Figures about the collection and the searches so far, or the loading progress."""
    collection = store.collection
    if collection is None:
        return Stats(state=store.state, step=store.step, missing=store.missing, version=API_VERSION)
    return Stats(
        state="ready",
        version=API_VERSION,
        total_documents=len(collection.documents),
        indexed_terms=len(collection.index),
        postings=collection.postings,
        total_words=collection.total_words,
        total_queries=search_service.log.queries,
        average_search_time=search_service.log.average,
        stop_words=sorted(collection.stop_words),
        examples=_usable_examples(collection),
    )


@router.post("/reload", response_model=Stats, tags=["system"])
def reload():
    """Look for the data files again, after they were downloaded while the server was running."""
    if store.state in ("missing", "error"):
        store.state, store.step = "loading", "Starting"
        store.start()
    return stats()


@router.post("/search", response_model=SearchResponse, tags=["search"])
def normal_search(request: SearchRequest):
    return search_service.search(
        request.query, False, request.page, request.page_size, request.sort, store.get()
    )


@router.post("/search/wildcard", response_model=SearchResponse, tags=["search"])
def wildcard_search(request: WildcardRequest):
    """``*`` stands for any letters, ``?`` for exactly one. Several patterns and words may be combined."""
    with _turn("wildcard"):
        return search_service.search(
            request.pattern, True, request.page, request.page_size, request.sort, store.get()
        )


@router.get("/documents/{doc_id}", response_model=DocumentResponse, response_model_exclude_none=True, tags=["documents"])
def read_document(doc_id: int, q: QueryText = "", mode: Mode = "normal"):
    with _turn(mode):
        return search_service.read_document(doc_id, q, mode == "wildcard", store.get())


@router.get(
    "/documents/{doc_id}/passages",
    response_model=PassagesResponse,
    response_model_exclude_none=True,
    tags=["documents"],
)
def read_passages(doc_id: int, q: QueryText, mode: Mode = "normal"):
    """The text around every occurrence, shown while the pointer moves along a strip."""
    with _turn(mode):
        return search_service.passages(doc_id, q, mode == "wildcard", store.get())


@router.get("/documents/{doc_id}/score", response_model=ScoreBreakdown, tags=["documents"])
def score_breakdown(doc_id: int, q: QueryText, mode: Mode = "normal"):
    """Every number in the document's score for this search, term by term."""
    with _turn(mode):
        return insight_service.score_breakdown(doc_id, q, mode == "wildcard", store.get())


@router.get("/terms/{word}", response_model=TermDetail, tags=["index"])
def term(word: Annotated[str, Path(max_length=60)]):
    """What the inverted index holds for one word."""
    return insight_service.term_detail(word, store.get())


@router.get("/directory", response_model=DirectoryPage, tags=["index"])
def directory(
    q: Annotated[str, Query(max_length=200, description="The word or pattern being typed")] = "",
    limit: Annotated[int, Query(ge=1, le=1200)] = 200,
):
    """A page of the alphabetical list of indexed words."""
    return store.get().directory_page(q, limit)


@router.get("/archive", response_model=Archive, tags=["archive"])
def archive():
    """Where every article stands. Similar articles are neighbours."""
    return archive_service.archive(store.get())


@router.get("/preview", response_model=Preview, response_model_exclude_none=True, tags=["archive"])
def preview(q: QueryText = "", mode: Mode = "normal"):
    """The matches for a query that is being typed, and the first few pages. Not counted as a search."""
    with _turn(mode):
        return archive_service.preview(q, mode == "wildcard", store.get())


@router.get("/explain", response_model=Explanation, tags=["index"])
def explain(text: Annotated[str, Query(max_length=200)]):
    """What preprocessing does to a sentence, step by step."""
    return search_service.explain(text, store.get())
