"""The collection saved in the form the server reads fastest. scripts/build_serving_data.py writes it.

build_collection reads every article and the whole JSON index, and works out the vocabulary again:
about a minute for the full collection, every time the server starts. Saved here once, the same
collection loads in a second or two, which also lets it run where processes start often, such as
serverless functions. The folder holds:

    lexicon.json.gz  the index terms, the documents (title, address, length), the words of every stem,
                     the stop words and accented spellings
    postings.npz     the inverted index as arrays, see collection.TermIndex
    positions.npz    where every posting's term stands, read only when the term page asks for it
    texts.sqlite     the article texts, compressed one by one, read when an article is shown
"""

import gzip
import json
import os
import sqlite3
import tempfile
import threading
import zlib
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.services.collection import Collection, Positions, StoredDocument, TermIndex

FORMAT = 1
LEXICON, POSTINGS, POSITIONS, TEXTS = "lexicon.json.gz", "postings.npz", "positions.npz", "texts.sqlite"
FILES = (LEXICON, POSTINGS, POSITIONS, TEXTS)


def available(folder) -> bool:
    return all((Path(folder) / name).is_file() for name in FILES)


class TextStore:
    """Reads article texts from texts.sqlite, keeping the last few at hand."""

    def __init__(self, path: Path):
        # Read-only and immutable: nothing is locked or written, so a read-only disk is fine.
        self._address = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
        self._connection: sqlite3.Connection | None = None
        self._lock = threading.Lock()
        self.read = lru_cache(maxsize=64)(self._read)

    def _read(self, doc_id) -> str:
        with self._lock:
            if self._connection is None:
                self._connection = sqlite3.connect(self._address, uri=True, check_same_thread=False)
            row = self._connection.execute("SELECT content FROM texts WHERE doc_id = ?", (doc_id,)).fetchone()
        return zlib.decompress(row[0]).decode("utf-8") if row else ""


def save(collection: Collection, folder) -> None:
    """Write the collection to ``folder``. The files are made aside and then moved in, the lexicon last."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    index = collection.index
    positions = collection.positions_table()
    with tempfile.TemporaryDirectory(dir=folder) as work:
        work = Path(work)
        np.savez_compressed(work / POSTINGS, columns=index.columns, counts=index.counts, lengths=index.lengths)
        np.savez_compressed(work / POSITIONS, counts=positions.counts, gaps=positions.gaps)

        connection = sqlite3.connect(work / TEXTS)
        with connection:
            connection.execute("CREATE TABLE texts (doc_id INTEGER PRIMARY KEY, content BLOB NOT NULL)")
            connection.executemany(
                "INSERT INTO texts VALUES (?, ?)",
                (
                    (document.doc_id, zlib.compress(document.content.encode("utf-8"), 9))
                    for document in collection.documents.values()
                ),
            )
        connection.execute("VACUUM")
        connection.close()

        lexicon = {
            "format": FORMAT,
            "terms": index.terms,
            "doc_ids": index.doc_ids,
            "documents": [
                [document.doc_id, document.title, document.url, document.length]
                for document in collection.documents.values()
            ],
            # Only the counts of words that can be found are needed.
            "stems": {
                stem: [[word, collection.word_documents[word]] for word in words]
                for stem, words in collection.words_by_stem.items()
            },
            "stop_words": sorted(collection.stop_words),
            "spellings": {word: sorted(spellings) for word, spellings in collection.spellings.items()},
        }
        with gzip.open(work / LEXICON, "wt", encoding="utf-8", compresslevel=6) as file:
            json.dump(lexicon, file, ensure_ascii=False, separators=(",", ":"))

        for name in (POSTINGS, POSITIONS, TEXTS, LEXICON):
            os.replace(work / name, folder / name)


def _positions(path: Path) -> Positions:
    with np.load(path) as arrays:
        return Positions(arrays["counts"], arrays["gaps"])


def load(folder, report=lambda step: None) -> Collection:
    folder = Path(folder)
    report("Reading the vocabulary")
    with gzip.open(folder / LEXICON, "rt", encoding="utf-8") as file:
        lexicon = json.load(file)
    if lexicon.get("format") != FORMAT:
        raise ValueError(f"{folder} holds format {lexicon.get('format')}; run scripts/build_serving_data.py again.")

    report("Opening the inverted index")
    with np.load(folder / POSTINGS) as arrays:
        index = TermIndex(lexicon["terms"], lexicon["doc_ids"], arrays["columns"], arrays["counts"], arrays["lengths"])
    texts = TextStore(folder / TEXTS)
    documents = {
        doc_id: StoredDocument(doc_id, title, url, length, texts) for doc_id, title, url, length in lexicon["documents"]
    }

    report("Sorting the vocabulary")
    words_by_stem = {stem: [word for word, _ in pairs] for stem, pairs in lexicon["stems"].items()}
    word_documents = Counter({word: count for pairs in lexicon["stems"].values() for word, count in pairs})
    spellings = {word: set(spellings) for word, spellings in lexicon["spellings"].items()}
    return Collection(
        documents,
        index,
        words_by_stem,
        word_documents,
        set(lexicon["stop_words"]),
        spellings,
        positions=lambda: _positions(folder / POSITIONS),
    )
