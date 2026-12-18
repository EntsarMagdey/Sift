"""Save the collection in the form the server loads in a second or two (backend/app/services/serving.py).

The server can read the indexing step's own files, but then it works everything out again on every
start: about a minute for the full collection. Run this once after build_index.py instead:

    python scripts/build_serving_data.py

It writes data/serving/ (or IR_SERVING_DIR), which the server then reads instead. To be sure nothing
changed, it loads the result again and compares the ranking of a few hundred searches with the
collection it was made from.
"""

import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]

from app.core import config  # noqa: E402
from app.services import serving  # noqa: E402
from app.services.collection import build_collection  # noqa: E402

CHECKED_SEARCHES = 300


def step(started: float):
    return lambda name: print(f"  {time.perf_counter() - started:6.1f}s  {name}", flush=True)


def check(built, saved) -> None:
    """The saved collection must answer exactly like the one it was made from."""
    assert len(saved.documents) == len(built.documents) and len(saved.index) == len(built.index)
    assert saved.words == built.words and saved.directory == built.directory
    terms = list(built.index)
    random.seed(1)
    for _ in range(CHECKED_SEARCHES):
        query = tuple(random.sample(terms, random.randint(1, 3)))
        assert saved.rank(query) == built.rank(query), query
    for pattern in ("comput*", "*ing", "te?t"):
        stems = tuple(built.stems_matching(pattern))
        assert saved.stems_matching(pattern) == list(stems) and saved.rank(stems) == built.rank(stems), pattern
    stem = max(terms[:2000], key=built.document_frequency)
    for doc_id in list(built.index[stem])[:20]:
        assert saved.positions(stem, doc_id) == built.positions(stem, doc_id)
        assert saved.documents[doc_id].content == built.documents[doc_id].content


def main() -> None:
    started = time.perf_counter()
    print(f"Reading {config.DOCUMENTS_FILE.name} and {config.INDEX_FILE.name}")
    built = build_collection(config.DOCUMENTS_FILE, config.INDEX_FILE, step(started))

    print(f"Saving to {config.SERVING_DIR}")
    serving.save(built, config.SERVING_DIR)
    for name in serving.FILES:
        size = (config.SERVING_DIR / name).stat().st_size
        print(f"  {name:16} {size / 2**20:7.1f} MB")

    print("Loading it again")
    loaded_at = time.perf_counter()
    saved = serving.load(config.SERVING_DIR)
    print(f"  loaded in {time.perf_counter() - loaded_at:.1f}s")
    check(built, saved)
    print(f"Same results for {CHECKED_SEARCHES} searches. Done in {time.perf_counter() - started:.0f}s.")


if __name__ == "__main__":
    main()
