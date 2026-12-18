# Data

Most data files are too large for the repository. They are published as
[GitHub Releases](https://github.com/EntsarMagdey/Information-Retrieval-System/releases) and kept out of Git
by `.gitignore`. Only their empty folders are committed.

The exception is `serving/`, the collection in the form the server loads in a second or two. It is committed
(about 60 MB), so the server and the website run straight after cloning, without the files below.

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
| `serving/` (committed) | `scripts/build_serving_data.py` | The index, the word list and the article texts in the form the server loads quickly |

`raw/` is needed only to parse the pages again. Searching and the web interface use `serving/`, or
`processed/` and `index/` when it is missing.

## Licence of the text

The articles come from [English Wikipedia](https://en.wikipedia.org) and are available under the
[Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) licence. Each
document keeps the address of its source page in its `url` field.
