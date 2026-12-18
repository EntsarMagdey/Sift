from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Mode = Literal["normal", "wildcard"]
Sort = Literal["relevance", "title", "longest", "shortest"]
SearchText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class Paging(BaseModel):
    page: int = Field(1, ge=1, le=1_000_000)
    page_size: int = Field(10, ge=1, le=50)
    sort: Sort = "relevance"


class SearchRequest(Paging):
    query: SearchText


class WildcardRequest(Paging):
    pattern: SearchText


class Stats(BaseModel):
    state: Literal["loading", "ready", "missing", "error"]
    step: str = ""
    missing: list[str] = []
    version: str
    total_documents: int = 0
    indexed_terms: int = 0
    postings: int = 0
    total_words: int = 0
    total_queries: int = 0
    average_search_time: float | None = None  # seconds; None before the first search
    stop_words: list[str] = []
    examples: list[str] = []


class DirectoryEntry(BaseModel):
    word: str
    documents: int
    match: bool


class DirectoryPage(BaseModel):
    entries: list[DirectoryEntry]
    matches: int


class Segment(BaseModel):
    """A run of text. Highlighted runs carry the query group and the number of the occurrence."""

    text: str
    group: int | None = None
    mark: int | None = None


class Token(BaseModel):
    text: str
    start: int
    end: int
    status: Literal["term", "stopword", "unsupported"]
    group: int | None


class Group(BaseModel):
    label: str
    kind: Literal["word", "pattern"]
    documents: int
    words: list[str]
    word_count: int
    suggestions: list[str]


class ScorePart(BaseModel):
    group: int
    hits: int
    score: float


class Result(BaseModel):
    rank: int
    doc_id: int
    title: str
    url: str
    length: int
    score: float
    snippet: str
    passage: list[Segment]
    opening: list[Segment]  # how the article begins
    parts: list[ScorePart]
    strip: list[tuple[int, int, int]]


class SearchResponse(BaseModel):
    query: str
    mode: Mode
    total_results: int
    search_time: float  # seconds
    page: int
    page_size: int
    total_pages: int
    sort: Sort
    matched_terms: list[str]
    tokens: list[Token]
    groups: list[Group]
    results: list[Result]


class Section(BaseModel):
    heading: str | None
    heading_runs: list[Segment] | None = None  # the heading with its query words marked, when it has any
    paragraphs: list[list[Segment]]


class MatchedWord(BaseModel):
    word: str
    group: int
    count: int


class DocumentResponse(BaseModel):
    doc_id: int
    title: str
    url: str
    length: int
    score: float | None
    parts: list[ScorePart]
    matched_words: list[MatchedWord]
    tokens: list[Token]
    groups: list[Group]
    opening: list[Segment]
    sections: list[Section]


class Passage(BaseModel):
    mark: int
    group: int
    bin: int
    segments: list[Segment]


class PassagesResponse(BaseModel):
    items: list[Passage]


class Archive(BaseModel):
    places: list[tuple[int, float, float, str]]  # document, x, y, title


class PreviewPage(BaseModel):
    doc_id: int
    title: str
    passage: list[Segment]


class Preview(BaseModel):
    total: int
    matches: list[tuple[int, float]]  # document, strength from 0 to 1
    pages: list[PreviewPage]


class ExplainedTerm(BaseModel):
    word: str
    stem: str
    documents: int
    occurrences: int
    idf: float


class Explanation(BaseModel):
    tokens: list[str]
    folded: list[str]
    kept: list[str]
    terms: list[ExplainedTerm]


class ScoreTerm(BaseModel):
    stem: str
    word: str
    tf: int
    df: int
    idf: float
    saturated: float  # tf·(k1+1) / (tf + k1·norm)
    repeats: int  # how often the word was typed
    weight: float


class ScoreGroup(BaseModel):
    group: int
    label: str
    kind: Literal["word", "pattern"]
    score: float
    terms: list[ScoreTerm]
    hidden_terms: int
    hidden_score: float


class ScoreBreakdown(BaseModel):
    doc_id: int
    title: str
    total_documents: int
    words: int  # every word of the article, as the result list counts them
    length: int  # the words left in the index once common words are dropped
    average_length: float
    k1: float
    b: float
    norm: float  # 1 − b + b·length/average
    score: float
    groups: list[ScoreGroup]


class TermSpread(BaseModel):
    label: str
    documents: int


class TermPosting(BaseModel):
    doc_id: int
    title: str
    tf: int
    length: int
    weight: float
    positions: list[int]
    span: int  # tokens in the article, the scale of positions


class TermDetail(BaseModel):
    text: str
    state: Literal["found", "missing", "stopword", "empty"]
    word: str | None = None
    stem: str | None = None
    suggestions: list[str] = []
    spellings: list[str] = []
    documents: int = 0
    total_documents: int = 0
    occurrences: int = 0
    idf: float = 0
    commoner_than: float = 0  # share of index terms in fewer documents
    spread: list[TermSpread] = []
    postings: list[TermPosting] = []
