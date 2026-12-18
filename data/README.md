# Data

The data files are too large for the repository. They are published as
[GitHub Releases](https://github.com/EntsarMagdey/Information-Retrieval-System/releases) and kept out of Git
by `.gitignore`. Only the empty folders are committed.

## Getting the data

From the project folder:

```bash
python scripts/download_assets.py
```

The script downloads what is missing, cleans the documents and builds the index (about 8 minutes the first
time). Running it again keeps the files that are already there.

## What goes where

| File | Made by | Contents |
| --- | --- | --- |
| `raw/html/doc_00001.html` … `doc_03000.html` | `crawler/` | The 3,000 crawled Wikipedia pages |
| `raw/metadata.jsonl` | `crawler/` | URL, title, language and file name of every page |
| `processed/parsed_documents.jsonl` | `main.py`, `export_jsonl.py`, `scripts/clean_documents.py` | One document per line: `doc_id`, `url`, `title`, `content`, `language`, `source`, `html_file` |
| `index/inverted_index.json` | `build_index.py` | `term → doc_id → {frequency, positions}`: 191,882 terms, 2,905,476 postings, about 165 MB |
| `index/vocabulary.json` | `build_index.py` | Every indexed word with its stem, for wildcard search |

`raw/` is needed only to parse the pages again. Searching and the web interface use `processed/` and `index/`.

## Licence of the text

The articles come from [English Wikipedia](https://en.wikipedia.org) and are available under the
[Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) licence. Each
document keeps the address of its source page in its `url` field.
