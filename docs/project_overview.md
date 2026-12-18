# Project Overview

This project is a small search engine for English Wikipedia articles. It collects 3000 pages, builds an inverted index from their text, and answers a query with a ranked list of documents.

## Requirements

| Requirement | How it is met |
|---|---|
| Collect at least 3000 English web documents | The crawler saved 3000 Wikipedia pages; the language of each was checked |
| Extract the text of the HTML pages | BeautifulSoup parser; the result is stored in SQL Server and exported to JSONL |
| Preprocess the text | Tokenization, punctuation removal, case folding, stop-word removal, Porter stemming |
| Build an inverted index | Positional index: for every term, its documents, frequencies and positions |
| Rank by TF-IDF | Term frequency (as in BM25) multiplied by smoothed inverse document frequency, added up per document |
| Normal and wildcard queries | `data mining`, `comput*`, `*ing`, `te?t` |
| Show ranked results with ID, URL and score | Web interface and search API |

## The collection

| Measure | Value |
|---|---|
| Documents | 3000 |
| Unique index terms | 191,882 |
| Term-document pairs | 2,905,476 |
| Index file | about 165 MB |

## Known limits

- A normal search returns documents that contain any of the query words, not only those that contain all of them.
- The title of an article is not weighted more than its text. Searched by its own title, an article comes first in 84% of cases; a broader article can come first, as "Distributed artificial intelligence" does for "artificial intelligence".
- Words in scripts other than Latin, such as Greek, are not indexed.
- Text that Wikipedia shows in tables is not indexed, because the parser removes tables.
- Phrase search is not available, although the index already stores the positions it would need.

See [system_architecture.md](system_architecture.md) for how the parts work together, [team_contributions.md](team_contributions.md) for who built what, and the [README](../README.md) for setup.
