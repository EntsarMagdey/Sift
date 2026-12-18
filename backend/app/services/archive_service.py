"""The collection as an archive of sheets: where every article stands, and which ones a query calls up."""

import json
import logging
import math
from functools import lru_cache

from app.core import config
from app.services import text_service
from app.services.collection import Collection
from app.services.query_service import InvalidPatternError, analyse, check_pattern

logger = logging.getLogger(__name__)

WEAKEST = 0.02  # matches below this share of the best score are too faint to see
PAGES = 5


def _read_places() -> list[list]:
    try:
        return json.loads(config.MAP_FILE.read_text(encoding="utf-8"))["places"]
    except (OSError, ValueError, KeyError):
        logger.warning("No usable map at %s; articles are placed in a plain spiral.", config.MAP_FILE)
        return []


def _spiral(number: int, total: int) -> tuple[float, float]:
    """An even spread for articles the map doesn't know."""
    distance, angle = math.sqrt((number + 0.5) / total), number * 2.399963
    return round(distance * math.cos(angle), 4), round(distance * math.sin(angle), 4)


@lru_cache(maxsize=1)
def archive(collection: Collection) -> dict:
    """Positions run from -1 to 1. scripts/build_map.py works them out from the words articles share."""
    known = {doc_id: (x, y) for doc_id, x, y in _read_places()}
    # A map made for another collection would put articles in meaningless places.
    fits = len(known.keys() & collection.documents.keys()) >= 0.9 * len(collection.documents)
    places = []
    for number, document in enumerate(collection.documents.values()):
        place = known.get(document.doc_id) if fits else None
        x, y = place or _spiral(number, len(collection.documents))
        places.append((document.doc_id, x, y, document.title))
    return {"places": places}


def preview(query: str, wildcard: bool, collection: Collection) -> dict:
    """Every match with its strength, best first (the best has 1), and the text of the first few."""
    nothing = {"total": 0, "matches": [], "pages": []}
    if not query.strip():
        return nothing
    if wildcard:
        try:
            check_pattern(query)
        except InvalidPatternError:
            return nothing  # still being typed
    analysis = analyse(query, wildcard, collection)
    rows = [row for row in collection.rank(tuple(analysis.terms())) if row["doc_id"] in collection.documents]
    if not rows:
        return nothing
    best = rows[0]["score"]
    pages = []
    for row in rows[:PAGES]:
        document = collection.documents[row["doc_id"]]
        marks = text_service.find_marks(document, analysis)
        pages.append(
            {
                "doc_id": document.doc_id,
                "title": document.title,
                "passage": text_service.best_snippet(document.content, marks),
            }
        )
    return {
        "total": len(rows),
        "matches": [(row["doc_id"], round(row["score"] / best, 3)) for row in rows if row["score"] >= best * WEAKEST],
        "pages": pages,
    }
