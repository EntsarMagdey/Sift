# Team Contributions

| Member | Responsibility | Delivered | Where |
|---|---|---|---|
| Asmaa (Person 1) | Web crawler | Page download, URL and robots.txt checks, duplicate and language checks, 3000 saved pages | `crawler/` |
| Doha (Person 2) | HTML parsing and database | Text extraction, language detection, SQL Server storage, JSONL export | `parser/`, `database/`, `main.py`, `export_jsonl.py`, `scripts/checks/` |
| Mariam (Person 3) | Tokenization and preprocessing | Tokenizer, the preprocessing steps, original word positions | `indexing/tokenizer.py`, `indexing/preprocessing.py` |
| Islam (Person 4) | Inverted index | Building, saving and loading the positional index | `indexing/inverted_index.py`, `build_index.py` |
| Esraa (Person 5) | TF-IDF and ranking | TF, IDF, scores and the order of results | `ranking/` |
| Entsar (Person 6) | Retrieval and wildcard search | Normal search, `*` and `?` patterns | `retrieval/` |
| Mohamed (Person 7) | User interface and integration | React interface, search API, data download script | `frontend/`, `backend/`, `scripts/` |

More detail:

- Person 1: [crawler/README.md](../crawler/README.md)
- Person 2: [parsing_and_database.md](parsing_and_database.md)
- Person 3: [preprocessing.md](preprocessing.md)
- Person 4: [indexing.md](indexing.md)
- Person 7: [frontend/README.md](../frontend/README.md)
