import json
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.core import config
from app.core.cache import shared_cache
from app.main import app
from app.services import serving, text_service
from app.services.collection import Document, build_collection, store
from app.services.query_service import analyse
from indexing.inverted_index import build_inverted_index, save_index
from indexing.preprocessing import preprocess, preprocess_with_positions, remove_punctuation
from indexing.tokenizer import tokenize
from ranking.ranking import rank_documents
from parser.text_cleaning import clean_article_text
from retrieval.normal_search import normal_search
from retrieval.wildcard_search import wildcard_search

TEXTS = {
    # As parser/text_cleaning.py leaves it: headings end with SECTION_END, closing sections are gone.
    1: clean_article_text(
        "Computers are computing machines . The word café is indexed , and so is computer science . "
        "History [ edit ] Early computers filled rooms . Uses [ edit ] Calculator . See also [ edit ] Abacus"
    ),
    2: "Data mining finds patterns in data . Mining data needs computers and testing .",
    3: "Whales are singing in the ocean . The text mentions no machines at all .",
    4: "",
}


# Every test runs twice: on the collection build_collection works out from the indexing step's files,
# and on the same collection saved by app.services.serving and loaded again, as the server uses it.
@pytest.fixture(scope="module", params=["built", "saved"])
def collection(request, tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    documents, index = folder / "docs.jsonl", folder / "index.json"
    with open(documents, "w", encoding="utf-8") as file:
        for doc_id, content in TEXTS.items():
            record = {"doc_id": doc_id, "title": f"Doc {doc_id} - Wikipedia", "url": f"https://x/{doc_id}", "content": content}
            file.write(json.dumps(record) + "\n")
    save_index(build_inverted_index({i: preprocess_with_positions(text) for i, text in TEXTS.items()}), index)
    built = build_collection(documents, index)
    if request.param == "built":
        return built
    serving.save(built, folder / "serving")
    return serving.load(folder / "serving")


@pytest.fixture
def client(collection, monkeypatch):
    monkeypatch.setattr(store, "collection", collection)
    monkeypatch.setattr(store, "start", lambda: None)
    with TestClient(app) as test_client:
        yield test_client


def get(client, path, **params):
    response = client.get(f"/api{path}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def search(client, query, **options):
    response = client.post("/api/search", json={"query": query, **options})
    assert response.status_code == 200, response.text
    return response.json()


def wildcard(client, pattern, **options):
    response = client.post("/api/search/wildcard", json={"pattern": pattern, **options})
    assert response.status_code == 200, response.text
    return response.json()


def test_response_follows_the_agreed_contract(client):
    data = search(client, "data mining")
    assert {"query", "total_results", "search_time", "results"} <= data.keys()
    assert {"doc_id", "title", "url", "score", "snippet"} <= data["results"][0].keys()
    assert data["results"][0]["title"] == "Doc 2"


def test_normal_search_matches_the_projects_own_search(client, collection):
    for query in ["data mining", "The COMPUTER", "mining data data", "machines in the ocean"]:
        expected = normal_search(query, collection.index, len(collection.documents))
        found = search(client, query)["results"]
        assert [(row["doc_id"], row["score"]) for row in found] == [
            (row["doc_id"], pytest.approx(row["score"])) for row in expected
        ]


def test_query_terms_equal_the_projects_preprocessing(collection):
    for query in ["Data mining, data!", "What is the computer?", "singing whales", "comput* data"]:
        known = [term for term in preprocess(query) if term in collection.index]
        assert sorted(analyse(query, False, collection).terms()) == sorted(known)


def test_score_parts_and_strip_add_up(client):
    for data in (search(client, "data mining"), wildcard(client, "comput* data"), wildcard(client, "*ing")):
        assert data["results"]
        for row in data["results"]:
            assert sum(part["score"] for part in row["parts"]) == pytest.approx(row["score"])
            for part in row["parts"]:
                assert sum(n for group, _, n in row["strip"] if group == part["group"]) == part["hits"]


def test_wildcards_match_the_words_people_read(client):
    ids = lambda pattern: {row["doc_id"] for row in wildcard(client, pattern)["results"]}
    assert ids("*ing") == {1, 2, 3}
    assert ids("computer*") == {1, 2}
    assert ids("te?t") == {3}
    assert ids("comput* ocean") == {1, 2, 3}
    assert set(wildcard(client, "comput*")["matched_terms"]) == {"computer", "computers", "computing"}


@pytest.mark.parametrize("pattern", ["computer", "*", "? ?", "caf*λ", "data *"])
def test_invalid_patterns_are_explained(client, pattern):
    response = client.post("/api/search/wildcard", json={"pattern": pattern})
    assert response.status_code == 400 and isinstance(response.json()["detail"], str)


def test_empty_query_is_refused(client):
    assert client.post("/api/search", json={"query": "   "}).status_code == 422


@pytest.mark.parametrize("query", ["the of", "*", "???", "λόγος", "zzzz", "!!!", "\\", "_", "日本", "<b>"])
def test_queries_without_results_are_answered(client, query):
    assert search(client, query)["results"] == []


def test_unusable_words_are_reported(client):
    assert [token["status"] for token in search(client, "the λόγος data")["tokens"]] == ["stopword", "unsupported", "term"]


def test_misspelling_gets_a_suggestion(client):
    assert "computers" in search(client, "computrs")["groups"][0]["suggestions"]


def test_sorting_keeps_the_relevance_rank(client):
    by_relevance = search(client, "computers machines")["results"]
    by_length = search(client, "computers machines", sort="shortest")["results"]
    assert [row["length"] for row in by_length] == sorted(row["length"] for row in by_length)
    assert {(row["doc_id"], row["rank"]) for row in by_length} == {(row["doc_id"], row["rank"]) for row in by_relevance}


def test_pages(client):
    first, second = (search(client, "computers machines", page_size=1, page=page) for page in (1, 2))
    assert first["total_pages"] == first["total_results"] > 1
    assert (first["results"][0]["rank"], second["results"][0]["rank"]) == (1, 2)


def test_stats_count_searches(client):
    before = get(client, "/stats")
    search(client, "data")
    search(client, "data", page=2)
    after = get(client, "/stats")
    assert after["total_queries"] == before["total_queries"] + 1
    assert after["average_search_time"] > 0
    assert after["total_documents"] == 4 and after["indexed_terms"] > 10


def test_word_positions_agree_with_the_tokenizer():
    for text in [*TEXTS.values(), "x_y U.S. don't naïve 3rd a1-b2 C++"]:
        assert text_service.WORD.findall(text) == tokenize(text)


def test_document_is_split_into_sections_without_losing_marks(client):
    document = get(client, "/documents/1", q="computer calculator")
    assert [section.get("heading") for section in document["sections"]] == [None, "History", "Uses"]
    shown = [run["mark"] for s in document["sections"] for p in s["paragraphs"] for run in p if "mark" in run]
    assert shown == list(range(sum(word["count"] for word in document["matched_words"])))
    assert document["title"] == "Doc 1"


def test_words_in_headings_are_marked_too(client):
    """Every occurrence the score counts can be stepped to, those in section titles included."""
    document = get(client, "/documents/1", q="history uses rooms")
    runs = [
        run
        for section in document["sections"]
        for paragraph in [section.get("heading_runs", []), *section["paragraphs"]]
        for run in paragraph
    ]
    shown = [run["mark"] for run in runs if "mark" in run]
    assert shown == list(range(sum(word["count"] for word in document["matched_words"])))
    headings = {section["heading"]: section.get("heading_runs") for section in document["sections"] if section.get("heading")}
    assert "".join(run["text"] for run in headings["History"]) == "History"
    assert headings["History"][0]["group"] == 0 and headings["Uses"][0]["group"] == 1


@pytest.mark.parametrize("path", ["/api/documents/1", "/api/documents/1/passages", "/api/documents/1/score"])
def test_patterns_a_search_refuses_are_refused_everywhere(client, path):
    assert client.get(path, params={"q": "*", "mode": "wildcard"}).status_code == 400
    assert client.get(path, params={"q": "comput*", "mode": "wildcard"}).status_code == 200


def test_document_score_equals_its_search_score(client):
    for mode, find in (("normal", search), ("wildcard", wildcard)):
        for row in find(client, "comput* data")["results"]:
            document = get(client, f"/documents/{row['doc_id']}", q="comput* data", mode=mode)
            assert document["score"] == pytest.approx(row["score"])


def test_empty_document_and_unknown_document(client):
    assert get(client, "/documents/4")["sections"] == []
    assert client.get("/api/documents/999").status_code == 404


def test_passages_cover_the_strip(client):
    strip = search(client, "data")["results"][0]["strip"]
    items = get(client, "/documents/2/passages", q="data")["items"]
    assert [(item["group"], item["bin"]) for item in items] == [(group, place) for group, place, _ in strip]


def test_directory(client):
    page = get(client, "/directory", q="comp", limit=5)
    assert all(entry["word"].startswith("comp") for entry in page["entries"] if entry["match"])
    assert page["matches"] >= 1
    assert get(client, "/directory", limit=3)["entries"]


def test_explanation_ends_with_the_projects_preprocessing(client):
    text = "The Computers are computing, data!"
    steps = get(client, "/explain", text=text)
    assert [term["stem"] for term in steps["terms"]] == preprocess(text)


def test_unknown_api_address_is_not_the_interface(client):
    assert client.get("/api/nothing").status_code == 404


def test_missing_data_is_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DOCUMENTS_FILE", tmp_path / "none.jsonl")
    monkeypatch.setattr(config, "INDEX_FILE", tmp_path / "none.json")
    monkeypatch.setattr(config, "SERVING_DIR", tmp_path / "none")
    monkeypatch.setattr(store, "collection", None)
    monkeypatch.setattr(store, "state", "loading")
    store.load()
    monkeypatch.setattr(store, "start", lambda: None)
    with TestClient(app) as client:
        stats = get(client, "/stats")
        assert stats["state"] == "missing" and stats["missing"] == ["documents", "index"]
        assert client.post("/api/search", json={"query": "x"}).status_code == 503

def test_broad_patterns_rank_like_the_ranking_module(collection):
    terms = (*collection.index, *list(collection.index)[:3])
    assert collection._rank(terms) == rank_documents(terms, collection.index, len(collection.documents))


def test_tokens_hold_no_punctuation():
    for text in TEXTS.values():
        tokens = tokenize(text + " snake_case it's A.I. 3.14 x-ray")
        assert remove_punctuation(tokens) == tokens


def test_archive_places_every_document_once(client):
    places = get(client, "/archive")["places"]
    assert sorted(place[0] for place in places) == sorted(TEXTS)
    assert all(-1 <= x <= 1 and -1 <= y <= 1 for _, x, y, _ in places)


def test_preview_follows_the_ranking_and_is_not_a_search(client):
    before = get(client, "/stats")["total_queries"]
    preview = get(client, "/preview", q="computers")
    assert get(client, "/stats")["total_queries"] == before
    found = search(client, "computers")
    assert preview["total"] == found["total_results"]
    best = found["results"][0]["score"]
    assert preview["matches"] == [[row["doc_id"], round(row["score"] / best, 3)] for row in found["results"]]


def test_preview_pages_hold_the_same_text_as_the_results(client):
    pages = get(client, "/preview", q="computers")["pages"]
    results = search(client, "computers")["results"][:5]
    assert [page["title"] for page in pages] == [row["title"] for row in results]
    assert ["".join(run["text"] for run in page["passage"]) for page in pages] == [row["snippet"] for row in results]


def test_preview_accepts_unfinished_input(client):
    for options in ({"q": ""}, {"q": "*", "mode": "wildcard"}, {"q": "the"}, {"q": "zzz"}):
        assert get(client, "/preview", **options) == {"total": 0, "matches": [], "pages": []}


def test_accented_words_are_found_with_or_without_accents(client):
    for query in ("café", "cafe", "CAFÉ"):
        results = search(client, query)["results"]
        assert [row["doc_id"] for row in results] == [1]
        assert "café" in [run["text"] for run in results[0]["passage"] if "group" in run]


def test_wildcards_give_what_the_projects_wildcard_search_gives(client, collection):
    for pattern in ("comput*", "*ing", "te?t", "caf*"):
        expected = wildcard_search(pattern, collection.index, len(collection.documents), collection.words)
        found = wildcard(client, pattern)["results"]
        assert [(row["doc_id"], row["score"]) for row in found] == [
            (row["doc_id"], pytest.approx(row["score"])) for row in expected
        ]


def test_stored_text_holds_no_edit_links(collection):
    assert all("[ edit ]" not in document.content for document in collection.documents.values())


def test_opening_skips_notes_about_other_meanings():
    content = "For the film, see Black hole (disambiguation). Look up black hole . A black hole is a region of spacetime ."
    document = Document(1, "Black hole", "", content, 20)
    assert text_service.opening(document, [])[0]["text"].startswith("A black hole is a region")
    document = Document(2, "Something else", "", content, 20)
    assert text_service.opening(document, [])[0]["text"].startswith("For the film")


def test_shared_cache_works_out_simultaneous_calls_once():
    calls = []

    @shared_cache(maxsize=2)
    def slow(value):
        calls.append(value)
        time.sleep(0.05)
        if value < 0:
            raise ValueError
        return value * 2

    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(slow, [4] * 8)) == [8] * 8
    assert calls == [4]
    for _ in range(2):  # a failure is not remembered
        with pytest.raises(ValueError):
            slow(-1)
    assert calls == [4, -1, -1]


def test_score_breakdown_adds_up_to_the_ranked_score(client):
    for query, mode in [("computers science", "normal"), ("comput*", "wildcard")]:
        found = search(client, query) if mode == "normal" else wildcard(client, query)
        for row in found["results"]:
            breakdown = get(client, f"/documents/{row['doc_id']}/score", q=query, mode=mode)
            assert breakdown["score"] == pytest.approx(row["score"])
            # Both word counts are named: the one the result list shows, and the indexed one under it.
            assert breakdown["words"] == row["length"] >= breakdown["length"]
            for group in breakdown["groups"]:
                shown = sum(term["weight"] for term in group["terms"])
                assert shown + group["hidden_score"] == pytest.approx(group["score"])
                for term in group["terms"]:
                    assert term["weight"] == pytest.approx(term["repeats"] * term["saturated"] * term["idf"])


def test_term_detail_reads_the_index(client):
    found = get(client, "/terms/Computers")
    assert found["state"] == "found" and found["stem"] == "comput"
    assert found["documents"] == sum(bucket["documents"] for bucket in found["spread"])
    assert [posting["tf"] for posting in found["postings"]] == sorted((posting["tf"] for posting in found["postings"]), reverse=True)
    assert all(len(posting["positions"]) == posting["tf"] for posting in found["postings"])
    assert get(client, "/terms/the")["state"] == "stopword"
    assert get(client, "/terms/zzzzqx")["state"] == "missing"


def test_a_word_is_commoner_only_than_words_in_fewer_articles(client):
    assert get(client, "/terms/whales")["commoner_than"] == 0  # one article; no word is in fewer
    assert get(client, "/terms/computers")["commoner_than"] > 0  # in more articles than whales
