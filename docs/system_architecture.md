# System Architecture

## Data flow

```text
Crawler HTML + metadata
        ↓
HTML parser + language detector
        ↓
SQL Server Documents table
        ↓ export_jsonl.py
data/processed/parsed_documents.jsonl
        ↓ build_index.py
Preprocessing → positional inverted index (data/index/inverted_index.json)
        ↓
Normal or wildcard retrieval → TF-IDF ranking (BM25 term frequency)
        ↓
FastAPI server (backend/)
        ↓ JSON
React interface (frontend/)
```

The search path can run from the JSONL export and saved index without connecting
to SQL Server. `build_index.py` uses the document content and IDs from JSONL;
the API server reads the same file for titles, URLs, and text passages.

## Search API

`backend/` loads the documents and the index into memory once, which takes about
a minute, and then answers every search from there. It calls `preprocess` and
`rank_documents` from the modules above. For patterns that stand for very many
terms it adds up the same scores with NumPy, because that is much faster; a test
checks that both ways agree. In the finished setup the same server also delivers
the built interface. The requests are listed in
[frontend/README.md](../frontend/README.md).

## Text cleaning

Wikipedia adds an "[ edit ]" link after every section heading, and ends articles
with lists: See also, Notes, References, External links. These lists were about
27% of all text. `parser/text_cleaning.py` cuts the closing sections and puts a
paragraph separator (U+2029) after each heading instead of the edit link. The
HTML parser applies it to new pages; `scripts/clean_documents.py` applies it to an
existing `parsed_documents.jsonl`.

## Shared data formats

- A parsed JSONL row contains `doc_id`, `url`, `title`, `content`, and optional
  language and source metadata.
- The tokenizer keeps Latin letters with accents; case folding then removes the
  accents ("Gödel" → "godel"). Words in other scripts are not indexed.
- Preprocessing emits stemmed terms. `preprocess_with_positions` preserves
  zero-based positions from the original token stream, before stop-word removal.
- The index maps `term → doc_id → {frequency, positions}`.
- Search results are dictionaries containing `doc_id` and `score`, sorted by
  descending score.

## Ranking

For each matching query term, the system adds term frequency multiplied by
smoothed inverse document frequency. Term frequency is the one used by BM25:

```text
TF(t,d)  = f × (k1 + 1) / (f + k1 × (1 − b + b × len(d) / avglen))
IDF(t)   = log((N + 1) / (DF(t) + 1)) + 1
Score(d,q) = sum(TF(t,d) × IDF(t))
```

`f` is the frequency of `t` in `d`, `len(d)` the number of indexed terms in `d`,
`avglen` their average over all documents, `N` the number of documents and
`DF(t)` the number of documents containing the term. `k1 = 1.2` and `b = 0.75`
(`ranking/tf_idf.py`). Ties are ordered by document ID for consistent results.

The first version used raw term frequency. Every occurrence then added the same
amount, so long articles that repeat one query word came first. Searched by its
own title, an article came first for 45% of 400 sampled titles with raw term
frequency and for 84% with this formula.

## Wildcard behavior

Wildcard matching supports `*` for any number of characters and `?` for one
character. The index holds stems, so `build_index.py` also saves
`data/index/vocabulary.json`, every word of the documents (lowercase, without
accents, stop words left out) with its stem. A pattern is matched against those
words, so `*ing` finds words that end in "ing", and the stems of the matching
words are ranked as in a normal search. `retrieval/wildcard_search.py` and the
API server use the same function, so both give the same results.
