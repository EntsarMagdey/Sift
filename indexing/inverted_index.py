"""Build an inverted index with term, doc_id, frequency, and positions.

Index structure
---------------
{
    term: {
        doc_id: {
            "frequency": int,        # occurrences of term in the document
            "positions": [int, ...]  # 0-based positions inside the document
        },
        ...
    },
    ...
}

Input (from the preprocessing step, Person 3)
---------------------------------------------
{doc_id: ["artifici", "intellig", ...], ...}

For convenience, a document may also be given as a list of
``(term, position)`` pairs (the output of
``preprocessing.preprocess_with_positions``); in that case the given
positions are used as they are.
"""

import json
import os
import tempfile
from pathlib import Path


DEFAULT_INDEX_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "index" / "inverted_index.json"
)


def _iter_positioned_terms(tokens):
    """Yield (term, position) pairs for one document."""
    for position, item in enumerate(tokens):
        if isinstance(item, (tuple, list)):
            term, position = item
        else:
            term = item
        if term:
            yield term, position


def build_inverted_index(documents):
    """Build the inverted index from {doc_id: [tokens]}.

    Returns {term: {doc_id: {"frequency": n, "positions": [...]}}}.
    """
    index = {}

    for doc_id, tokens in documents.items():
        for term, position in _iter_positioned_terms(tokens or []):
            posting = index.setdefault(term, {}).setdefault(
                doc_id, {"frequency": 0, "positions": []}
            )
            posting["frequency"] += 1
            posting["positions"].append(position)

    return index


def save_index(index, path=None):
    """Save the index to a JSON file (default: data/index/inverted_index.json)."""
    path = Path(path) if path else DEFAULT_INDEX_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    # JSON object keys must be strings; load_index converts doc ids back to int.
    serializable = {
        term: {str(doc_id): posting for doc_id, posting in postings.items()}
        for term, postings in index.items()
    }

    # Write to a temp file first so a crash never leaves a half-written index.
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(serializable, file, ensure_ascii=False)
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise

    return path


def load_index(path=None):
    """Load a saved index. Returns {} if no index file exists yet."""
    path = Path(path) if path else DEFAULT_INDEX_PATH

    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as file:
        raw = json.load(file)

    index = {}
    for term, postings in raw.items():
        index[term] = {}
        for doc_id, posting in postings.items():
            key = int(doc_id) if doc_id.lstrip("-").isdigit() else doc_id
            index[term][key] = posting

    return index
