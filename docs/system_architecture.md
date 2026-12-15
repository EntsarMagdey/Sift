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
Normal or wildcard retrieval → TF-IDF ranking
        ↓
React frontend (Person 7, in progress)
```

The search path can run from the JSONL export and saved index without connecting
to SQL Server. `build_index.py` uses the document content and IDs from JSONL;
the frontend can use the same document metadata to display titles, URLs, and
content previews.

## Shared data formats

- A parsed JSONL row contains `doc_id`, `url`, `title`, `content`, and optional
  language and source metadata.
- Preprocessing emits stemmed terms. `preprocess_with_positions` preserves
  zero-based positions from the original token stream, before stop-word removal.
- The index maps `term → doc_id → {frequency, positions}`.
- Search results are dictionaries containing `doc_id` and `score`, sorted by
  descending score.

## Ranking

For each matching query term, the system adds raw term frequency multiplied by
smoothed inverse document frequency:

```text
TF(t,d) = frequency of t in d
IDF(t)  = log((N + 1) / (DF(t) + 1)) + 1
Score(d,q) = sum(TF(t,d) × IDF(t))
```

`N` is the number of documents in the collection and `DF(t)` is the number of
documents containing the term. Ties are ordered by document ID for consistent
results.

## Wildcard behavior

Wildcard matching supports `*` for any number of characters and `?` for one
character. Patterns are compared directly with the processed vocabulary saved in
the index. Since terms are stemmed during indexing, wildcard suffixes can differ
from the original unprocessed words.
