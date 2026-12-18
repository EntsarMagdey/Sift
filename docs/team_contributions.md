# Team Contributions

| Member | Responsibility | Delivered | Where |
|---|---|---|---|
| Person 1 | Web crawler | Page download, URL and robots.txt checks, duplicate and language checks, 3000 saved pages | `crawler/` |
| Person 2 | HTML parsing and database | Text extraction, language detection, SQL Server storage, JSONL export | `parser/`, `database/`, `main.py`, `export_jsonl.py` |
| Person 3 | Tokenization and preprocessing | Tokenizer, the preprocessing steps, original word positions | `indexing/tokenizer.py`, `indexing/preprocessing.py` |
| Person 4 | Inverted index | Building, saving and loading the positional index | `indexing/inverted_index.py`, `build_index.py` |
| Person 5 | TF-IDF and ranking | TF, IDF, scores and the order of results | `ranking/` |
| Person 6 | Retrieval and wildcard search | Normal search, `*` and `?` patterns | `retrieval/` |
| Person 7 | User interface and integration | React interface, search API, data download script | `frontend/`, `backend/`, `scripts/` |

More detail:

- Person 1: [crawler/README.md](../crawler/README.md)
- Persons 2 and 3: [README.md](../README.md)
- Person 4: [Indexing_README.md](../Indexing_README.md)
- Person 7: [frontend/README.md](../frontend/README.md)
