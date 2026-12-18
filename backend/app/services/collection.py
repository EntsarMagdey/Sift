"""The searchable collection held in memory: documents, inverted index and vocabulary."""

import difflib
import gc
import json
import logging
import threading
import time
from array import array
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.core import config
from app.core.cache import shared_cache
from indexing.inverted_index import load_index
from indexing.preprocessing import case_folding, fold_letters, get_stop_words, stemming
from indexing.tokenizer import tokenize
from ranking.ranking import rank_documents
from ranking.scoring import document_lengths
from ranking.tf_idf import inverse_document_frequency, saturated_term_frequency
from retrieval.wildcard_search import matching_stems, matching_terms

logger = logging.getLogger(__name__)

TITLE_SUFFIX = " - Wikipedia"
BROAD_PATTERN = 200  # index terms


class NotReadyError(Exception):
    """The collection is still loading, or its files are missing."""


@dataclass(eq=False)
class Document:
    doc_id: int
    title: str
    url: str
    content: str
    length: int  # number of tokens


class Collection:
    def __init__(
        self,
        documents: dict[int, Document],
        index: dict,
        word_documents: Counter,
        stop_words: set[str],
        spellings: dict[str, set[str]] | None = None,
    ):
        self.documents = documents
        self.index = index
        self.stop_words = stop_words
        self.postings = sum(len(postings) for postings in index.values())
        self.total_words = sum(document.length for document in documents.values())

        # The index stores stems ("comput"). These maps lead back to the words people read and type.
        vocabulary = [word for word in word_documents if word not in stop_words]
        self.words: dict[str, str] = {}
        words_by_stem: dict[str, list[str]] = defaultdict(list)
        for word, stem in zip(vocabulary, stemming(vocabulary)):
            if stem in index:
                self.words[word] = stem
                words_by_stem[stem].append(word)
        for words in words_by_stem.values():
            words.sort(key=lambda word: (-word_documents[word], word))
        self.words_by_stem = dict(words_by_stem)
        self.word_documents = word_documents
        # Words are folded ("godel"); the text also holds them with accents ("gödel").
        self.spellings = spellings or {}

        # Words shown in the directory: real-looking ones that occur in more than one document.
        minimum = 2 if len(documents) > 1 else 1
        self.directory = sorted(
            word for word in self.words if len(word) > 2 and word.isalpha() and word_documents[word] >= minimum
        )
        self.rank = shared_cache(maxsize=64)(self._rank)
        self.tally = shared_cache(maxsize=64)(self._tally)
        self._flatten()

    def _flatten(self) -> None:
        """The index once more, as plain arrays with the weight of every posting, so broad patterns are added up quickly."""
        self.column = {doc_id: number for number, doc_id in enumerate(self.documents)}
        self._row = {term: number for number, term in enumerate(self.index)}
        sizes, average = document_lengths(self.index)  # the ranking module keeps this for its own use too
        columns, counts, lengths, rarities = array("i"), array("i"), array("q"), array("d")
        for postings in self.index.values():
            before = len(columns)
            for doc_id, posting in postings.items():
                if doc_id in self.column:
                    columns.append(self.column[doc_id])
                    counts.append(posting["frequency"])
            lengths.append(len(columns) - before)
            rarities.append(inverse_document_frequency(len(self.documents), len(postings)))
        self._columns, self._counts = np.array(columns, np.int32), np.array(counts, np.int32)
        self._lengths = np.array(lengths, np.int64)
        self._starts = np.cumsum(self._lengths) - self._lengths
        document_size = np.array([sizes.get(doc_id, 0) for doc_id in self.documents], np.float64)
        # The same weight as ranking.tf_idf.bm25_weight, for all postings at once.
        self._weights = saturated_term_frequency(
            self._counts.astype(np.float64), document_size[self._columns], average
        ) * np.repeat(np.array(rarities, np.float64), self._lengths)

    def _tally(self, terms: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
        """Occurrences and score of these terms together, for every document in the order of ``column``."""
        size = len(self.documents)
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
        if len(terms) > BROAD_PATTERN:
            return self._rank_broad(terms)
        return rank_documents(terms, self.index, len(self.documents))

    def _rank_broad(self, terms: tuple[str, ...]) -> list[dict]:
        """The same result as rank_documents, for patterns such as *ing that stand for thousands of terms.

        rank_documents adds up one document of one term at a time; here numpy does it for all of them.
        tests/test_api.py checks that both agree.
        """
        hits, scores = self.tally(terms)
        rows = [
            {"doc_id": doc_id, "score": float(scores[number])} for doc_id, number in self.column.items() if hits[number]
        ]
        return sorted(rows, key=lambda row: (-row["score"], str(row["doc_id"])))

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
    index = load_index(index_file)

    report("Sorting the vocabulary")
    return Collection(documents, index, word_documents, get_stop_words(), dict(spellings))


class Store:
    """Loads the collection on a background thread, so the interface can show progress."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.state = "loading"  # loading, ready, missing, error
        self.step = "Starting"
        self.missing: list[str] = []
        self.collection: Collection | None = None

    def start(self) -> None:
        threading.Thread(target=self.load, name="collection-loader", daemon=True).start()

    def load(self) -> None:
        with self._lock:
            if self.state == "ready":
                return
            self.state, self.step = "loading", "Starting"
            names = {"documents": config.DOCUMENTS_FILE, "index": config.INDEX_FILE}
            self.missing = [name for name, path in names.items() if not path.is_file()]
            if self.missing:
                self.state = "missing"
                return

            started = time.perf_counter()
            # Millions of small objects are created here and all of them stay alive,
            # so letting the garbage collector scan them repeatedly only costs time.
            gc.disable()
            try:
                self.collection = build_collection(config.DOCUMENTS_FILE, config.INDEX_FILE, self._report)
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

    def get(self) -> Collection:
        if self.collection is None:
            raise NotReadyError("The search index is not loaded yet.")
        return self.collection


store = Store()
