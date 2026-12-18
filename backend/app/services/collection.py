"""The searchable collection: documents, inverted index and vocabulary.

There are two ways to get one. build_collection reads the files the indexing step writes (the parsed
documents and the JSON inverted index) and works everything out, which takes about a minute for the
full collection. app.services.serving saves that result once, and loads it again in a second or two
(scripts/build_serving_data.py). Both give the same Collection, and the same search results.
"""

import difflib
import gc
import json
import logging
import threading
import time
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.core import config
from app.core.cache import shared_cache
from indexing.inverted_index import load_index
from indexing.preprocessing import case_folding, fold_letters, get_stop_words, stemming
from indexing.tokenizer import tokenize
from ranking.tf_idf import inverse_document_frequency, saturated_term_frequency
from retrieval.wildcard_search import matching_stems, matching_terms

logger = logging.getLogger(__name__)

TITLE_SUFFIX = " - Wikipedia"


class NotReadyError(Exception):
    """The collection is still loading, or its files are missing."""


@dataclass(eq=False)
class Document:
    doc_id: int
    title: str
    url: str
    content: str
    length: int  # number of tokens


class StoredDocument(Document):
    """A document whose text stays on disk until it is shown."""

    def __init__(self, doc_id: int, title: str, url: str, length: int, texts) -> None:
        self.doc_id, self.title, self.url, self.length = doc_id, title, url, length
        self._texts = texts

    @property
    def content(self) -> str:
        return self._texts.read(self.doc_id)


class TermIndex(Mapping):
    """The inverted index as flat arrays instead of millions of small dictionaries.

    The postings of the term in row r are entries ``starts[r]`` to ``starts[r] + lengths[r]`` of
    ``columns`` (the document's place in ``doc_ids``) and ``counts`` (how often the term occurs there),
    in the order of the documents. Reading a term gives what the JSON index holds for it,
    ``{doc_id: {"frequency": n}}``, so the ranking modules work on it unchanged. Positions are kept
    apart, see Positions.
    """

    def __init__(self, terms: list[str], doc_ids: list, columns: np.ndarray, counts: np.ndarray, lengths: np.ndarray):
        self.terms = terms
        self.rows = {term: row for row, term in enumerate(terms)}
        self.doc_ids = doc_ids
        self.columns = np.asarray(columns, np.int32)
        self.counts = np.asarray(counts, np.int32)
        self.lengths = np.asarray(lengths, np.int64)
        self.starts = np.cumsum(self.lengths) - self.lengths

    @classmethod
    def from_dict(cls, index: dict, document_ids) -> tuple["TermIndex", "Positions"]:
        """Convert the index load_index returns. Documents the index knows but the collection doesn't
        get a column too, after the collection's own, as they count for document lengths."""
        doc_ids = list(document_ids)
        column = {doc_id: number for number, doc_id in enumerate(doc_ids)}
        columns, counts, lengths, position_counts, gaps = [], [], [], [], []
        for postings in index.values():
            entries = []
            for doc_id, posting in postings.items():
                if doc_id not in column:
                    column[doc_id] = len(doc_ids)
                    doc_ids.append(doc_id)
                entries.append((column[doc_id], posting))
            entries.sort(key=lambda entry: entry[0])
            for number, posting in entries:
                columns.append(number)
                if isinstance(posting, dict):
                    counts.append(posting.get("frequency", 0))
                    positions = sorted(posting.get("positions") or [])
                else:  # ranking.scoring counts a posting that is not a dict as one occurrence
                    counts.append(1)
                    positions = []
                position_counts.append(len(positions))
                before = 0
                for position in positions:
                    gaps.append(position - before)
                    before = position
            lengths.append(len(entries))
        index_arrays = cls(list(index), doc_ids, columns, counts, lengths)
        positions = Positions(np.array(position_counts, np.int32), np.array(gaps, np.uint32))
        return index_arrays, positions

    def span(self, row: int) -> slice:
        start = int(self.starts[row])
        return slice(start, start + int(self.lengths[row]))

    def __getitem__(self, term: str) -> dict:
        part = self.span(self.rows[term])
        return {
            self.doc_ids[column]: {"frequency": count}
            for column, count in zip(self.columns[part].tolist(), self.counts[part].tolist())
        }

    def __contains__(self, term) -> bool:
        return term in self.rows

    def __iter__(self):
        return iter(self.terms)

    def __len__(self) -> int:
        return len(self.terms)


class Positions:
    """Where the term of every posting stands in its document, in the order of TermIndex.columns.

    Posting p has ``counts[p]`` numbers in ``gaps``, each the distance from the one before (the first
    from 0). Small numbers compress well, and one posting is decoded without touching the others.
    """

    def __init__(self, counts: np.ndarray, gaps: np.ndarray):
        self.counts = counts
        self.gaps = gaps
        self.offsets = np.cumsum(counts, dtype=np.int64) - counts

    def get(self, posting: int) -> list[int]:
        start = int(self.offsets[posting])
        return np.cumsum(self.gaps[start : start + int(self.counts[posting])], dtype=np.int64).tolist()


def group_words(word_documents: Counter, stop_words: set[str], index: Mapping) -> dict[str, list[str]]:
    """The index stores stems ("comput"). This leads back to the words people read and type, the most
    widespread first."""
    vocabulary = [word for word in word_documents if word not in stop_words]
    words_by_stem: dict[str, list[str]] = defaultdict(list)
    for word, stem in zip(vocabulary, stemming(vocabulary)):
        if stem in index:
            words_by_stem[stem].append(word)
    for words in words_by_stem.values():
        words.sort(key=lambda word: (-word_documents[word], word))
    return dict(words_by_stem)


class Collection:
    def __init__(
        self,
        documents: dict[int, Document],
        index: TermIndex,
        words_by_stem: dict[str, list[str]],
        word_documents: Counter,
        stop_words: set[str],
        spellings: dict[str, set[str]] | None = None,
        positions: "Positions | Callable[[], Positions] | None" = None,
    ):
        self.documents = documents
        self.index = index
        self.stop_words = stop_words
        self.postings = len(index.columns)
        self.total_words = sum(document.length for document in documents.values())

        self.words_by_stem = words_by_stem
        self.words: dict[str, str] = {word: stem for stem, words in words_by_stem.items() for word in words}
        self.word_documents = word_documents
        # Words are folded ("godel"); the text also holds them with accents ("gödel").
        self.spellings = spellings or {}

        # Words shown in the directory: real-looking ones that occur in more than one document.
        minimum = 2 if len(documents) > 1 else 1
        self.directory = sorted(
            word for word in self.words if len(word) > 2 and word.isalpha() and word_documents[word] >= minimum
        )
        self._positions = positions
        self._positions_lock = threading.Lock()
        self.rank = shared_cache(maxsize=64)(self._rank)
        self.tally = shared_cache(maxsize=64)(self._tally)
        self._weigh()

    def _weigh(self) -> None:
        """The weight of every posting, so that whole queries are added up by numpy at once."""
        index = self.index
        self.column = {doc_id: number for number, doc_id in enumerate(index.doc_ids)}
        self._row = index.rows
        self._columns, self._counts = index.columns, index.counts
        self._lengths, self._starts = index.lengths, index.starts
        # What ranking.scoring.document_lengths works out from the index: the indexed words of every
        # document, and their average over the documents that have any.
        size = len(index.doc_ids)
        self._sizes = np.bincount(self._columns, self._counts, size).astype(np.int64)
        indexed = int(np.count_nonzero(np.bincount(self._columns, minlength=size)))
        self.average_length = int(self._sizes.sum()) / indexed if indexed else 0.0
        # math.log, not np.log: the same function as the ranking module, to the last digit.
        total = len(self.documents)
        rarities = np.fromiter(
            (inverse_document_frequency(total, df) for df in self._lengths.tolist()), np.float64, len(self._lengths)
        )
        # The same weight as ranking.tf_idf.bm25_weight, for all postings at once.
        self._weights = saturated_term_frequency(
            self._counts.astype(np.float64), self._sizes.astype(np.float64)[self._columns], self.average_length
        ) * np.repeat(rarities, self._lengths)

    def _tally(self, terms: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
        """Occurrences and score of these terms together, for every document in the order of ``column``."""
        size = len(self.column)
        known = Counter(term for term in terms if term in self._row)
        if not known:
            return np.zeros(size), np.zeros(size)
        rows = np.array([self._row[term] for term in known])
        repeats = np.array(list(known.values()))
        lengths = self._lengths[rows]
        # The places of all postings of these terms, one term after the other.
        places = np.repeat(self._starts[rows] - (np.cumsum(lengths) - lengths), lengths) + np.arange(lengths.sum())
        columns, counts = self._columns[places], self._counts[places]
        scores = np.repeat(repeats, lengths) * self._weights[places]
        return np.bincount(columns, counts, size), np.bincount(columns, scores, size)

    def _rank(self, terms: tuple[str, ...]) -> list[dict]:
        """The same result as ranking.rank_documents, worked out by numpy for all terms at once.

        rank_documents adds up one document of one term at a time, which takes seconds for patterns
        such as *ing that stand for thousands of terms. The sums are made in the same order, so the
        scores agree to the last digit; tests/test_api.py checks it.
        """
        hits, scores = self.tally(terms)
        rows = [
            {"doc_id": doc_id, "score": float(scores[number])} for doc_id, number in self.column.items() if hits[number]
        ]
        return sorted(rows, key=lambda row: (-row["score"], str(row["doc_id"])))

    # What the index says about one term, without reading all of it.

    def _place(self, stem: str, doc_id) -> int | None:
        """The number of the posting of ``stem`` in ``doc_id``, if there is one."""
        row, column = self._row.get(stem), self.column.get(doc_id)
        if row is None or column is None:
            return None
        part = self.index.span(row)
        place = part.start + int(np.searchsorted(self._columns[part], column))
        return place if place < part.stop and self._columns[place] == column else None

    def frequency(self, stem: str, doc_id) -> int:
        place = self._place(stem, doc_id)
        return 0 if place is None else int(self._counts[place])

    def document_frequency(self, stem: str) -> int:
        row = self._row.get(stem)
        return 0 if row is None else int(self._lengths[row])

    def occurrences(self, stem: str) -> int:
        row = self._row.get(stem)
        return 0 if row is None else int(self._counts[self.index.span(row)].sum())

    def indexed_length(self, doc_id) -> int:
        """The document's length as the ranking counts it: its indexed words, without stop words."""
        column = self.column.get(doc_id)
        return 0 if column is None else int(self._sizes[column])

    def positions_table(self) -> Positions | None:
        with self._positions_lock:
            if callable(self._positions):  # saved collections read them the first time they are needed
                self._positions = self._positions()
        return self._positions

    def positions(self, stem: str, doc_id) -> list[int]:
        place = self._place(stem, doc_id)
        table = self.positions_table() if place is not None else None
        return [] if table is None else table.get(place)

    def stems_matching(self, pattern: str) -> list[str]:
        """What a wildcard pattern stands for, decided exactly as retrieval.wildcard_search does."""
        return matching_stems(pattern, self.words)

    def suggest(self, word: str, limit: int = 3) -> list[str]:
        """Indexed words spelled almost like ``word``, the most widespread first."""
        low = bisect_left(self.directory, word[:1])
        high = bisect_left(self.directory, word[:1] + "￿")
        nearby = [other for other in self.directory[low:high] if abs(len(other) - len(word)) <= 2]
        close = difflib.get_close_matches(word, nearby, n=20, cutoff=0.76)
        if not close:
            return []
        closeness = {other: difflib.SequenceMatcher(None, other, word).ratio() for other in close}
        best = max(closeness.values())
        stems: dict[str, str] = {}
        for other in sorted(close, key=lambda other: -self.word_documents[other]):
            if closeness[other] >= best - 0.05:
                stems.setdefault(self.words[other], other)
        return list(stems.values())[:limit]

    def directory_page(self, text: str, limit: int) -> dict:
        """The part of the alphabetical word list that belongs to what is being typed."""
        text = fold_letters(text)
        if not text:
            return {"entries": self._entries(self._sample(limit)), "matches": 0}

        if "*" in text or "?" in text:
            found = [word for word in matching_terms(text, self.directory)]
            shown = found
            if len(found) > limit:
                shown = sorted(sorted(found, key=lambda word: -self.word_documents[word])[:limit])
            return {"entries": self._entries(shown, set(shown)), "matches": len(found)}

        first = bisect_left(self.directory, text)
        last = bisect_left(self.directory, text + "￿")
        # Keep a few neighbours before the match, the way a dictionary page would show it.
        start = max(0, min(first - min(6, limit // 10), len(self.directory) - limit))
        shown = self.directory[start : start + limit]
        return {"entries": self._entries(shown, set(self.directory[first:last])), "matches": last - first}

    @lru_cache(maxsize=8)
    def _sample(self, limit: int) -> list[str]:
        """One word from each of ``limit`` equal slices, A to Z, mixing common and rare ones."""
        size = len(self.directory)
        if size <= limit:
            return self.directory
        # Words found in nearly every article ("also", "called") say little about the collection.
        ceilings = [share * len(self.documents) for share in (0.3, 0.04, 0.12, 0.02, 0.2, 0.07)]
        sample = []
        for i in range(limit):
            words = self.directory[i * size // limit : (i + 1) * size // limit]
            ceiling = ceilings[i % len(ceilings)]
            fitting = [word for word in words if len(word) > 4 and self.word_documents[word] <= ceiling]
            sample.append(max(fitting or words, key=lambda word: self.word_documents[word]))
        return sample

    def _entries(self, words: list[str], matched: set[str] = frozenset()) -> list[dict]:
        return [
            {"word": word, "documents": self.word_documents[word], "match": word in matched} for word in words
        ]


def build_collection(documents_file, index_file, report=lambda step: None) -> Collection:
    report("Reading the documents")
    documents: dict[int, Document] = {}
    word_documents: Counter = Counter()
    spellings: dict[str, set[str]] = defaultdict(set)
    with open(documents_file, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            record = json.loads(line)
            content = record.get("content") or ""
            # No remove_punctuation here: the tokenizer only returns letters and digits, and over a whole
            # collection that step alone takes minutes. tests/test_api.py checks that it changes nothing.
            tokens = tokenize(content)
            word_documents.update(set(case_folding(tokens)))
            for token in set(tokens):
                if not token.isascii():
                    spellings[fold_letters(token)].add(token.lower())
            title = (record.get("title") or "").removesuffix(TITLE_SUFFIX).strip()
            documents[record["doc_id"]] = Document(
                doc_id=record["doc_id"],
                title=title or f"Document {record['doc_id']}",
                url=record.get("url") or "",
                content=content,
                length=len(tokens),
            )

    report("Opening the inverted index")
    index, positions = TermIndex.from_dict(load_index(index_file), documents)

    report("Sorting the vocabulary")
    stop_words = get_stop_words()
    words_by_stem = group_words(word_documents, stop_words, index)
    return Collection(documents, index, words_by_stem, word_documents, stop_words, dict(spellings), positions)


class Store:
    """Loads the collection, so the interface can show progress while it takes long.

    Saved collections (app.services.serving) load in a second or two, before the first request.
    Otherwise the files the indexing step writes are read on a background thread.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.state = "loading"  # loading, ready, missing, error
        self.step = "Starting"
        self.missing: list[str] = []
        self.collection: Collection | None = None

    def start(self) -> None:
        from app.services import serving

        if serving.available(config.SERVING_DIR):
            self.load()
        else:
            threading.Thread(target=self.load, name="collection-loader", daemon=True).start()

    def load(self) -> None:
        from app.services import serving

        with self._lock:
            if self.state == "ready":
                return
            self.state, self.step = "loading", "Starting"
            self.missing = []
            if serving.available(config.SERVING_DIR):
                build = lambda: serving.load(config.SERVING_DIR, self._report)
            else:
                names = {"documents": config.DOCUMENTS_FILE, "index": config.INDEX_FILE}
                self.missing = [name for name, path in names.items() if not path.is_file()]
                if self.missing:
                    self.state = "missing"
                    return
                build = lambda: build_collection(config.DOCUMENTS_FILE, config.INDEX_FILE, self._report)

            started = time.perf_counter()
            # Millions of small objects are created here and all of them stay alive,
            # so letting the garbage collector scan them repeatedly only costs time.
            gc.disable()
            try:
                self.collection = build()
                self.state = "ready"
                logger.info("Collection ready in %.1fs", time.perf_counter() - started)
            except Exception:
                logger.exception("Could not load the collection")
                self.state = "error"
            finally:
                gc.freeze()
                gc.enable()

    def _report(self, step: str) -> None:
        self.step = step

    def current(self) -> Collection | None:
        """The collection, if it is ready. A saved one is loaded here when it isn't yet: hosts that start
        a process for a request, such as serverless functions, may never run the startup hook."""
        from app.services import serving

        if self.collection is None and self.state == "loading" and serving.available(config.SERVING_DIR):
            self.load()
        return self.collection

    def get(self) -> Collection:
        collection = self.current()
        if collection is None:
            raise NotReadyError("The search index is not loaded yet.")
        return collection


store = Store()
