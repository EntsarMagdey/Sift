<div align="center">

<img src="frontend/public/logo.svg" alt="Sift logo" width="88">

# Sift

**A search engine over 3,000 English Wikipedia articles, built from the crawler to the ranked result.**

**[Try it live: sift-swart-mu.vercel.app](https://sift-swart-mu.vercel.app)**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![NLTK](https://img.shields.io/badge/NLTK-Porter%20stemmer-154F5B)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Three.js](https://img.shields.io/badge/Three.js-3D%20archive-000000?logo=threedotjs&logoColor=white)

</div>

Sift crawls 3,000 English Wikipedia pages, extracts and cleans their text, and builds a positional inverted
index of 191,882 terms. A query is preprocessed exactly like the documents and ranked with TF-IDF, using the
BM25 form of term frequency. Normal searches and wildcard patterns such as `comput*`, `*ing` and `te?t` are both
supported. The results are shown in a **React** interface served by a **FastAPI** backend, which calls the
project's own preprocessing, ranking and wildcard code, so the site and the Python modules always give the same
answer.

![Home page](docs/screenshots/home.png)

| Ranked results | Reading a document |
| --- | --- |
| ![Results](docs/screenshots/results.png) | ![Document](docs/screenshots/document.png) |
| **How a score is calculated** | **Inside the index** |
| ![Score breakdown](docs/screenshots/score.png) | ![Index explorer](docs/screenshots/index.png) |

## Results

| Measure | Value |
| --- | ---: |
| Documents crawled, parsed and indexed | **3,000** |
| Unique index terms | **191,882** |
| Term-document pairs (postings) | **2,905,476** |
| Normal search, after the index is loaded | **about 10-200 ms** |
| Articles that come first when searched by their own title | **84%** (45% with raw term frequency) |

The title measure was taken on 400 sampled articles. With raw term frequency every occurrence counts the same,
so long articles that repeat one query word came first. Limiting term frequency and adjusting it for document
length, as BM25 does, nearly doubled the share.

Example: the three best of 1,482 results for `data mining`.

| Rank | Document | Title | Score |
| ---: | ---: | --- | ---: |
| 1 | 305 | [Data mining](https://en.wikipedia.org/wiki/Data_mining) | 10.50 |
| 2 | 946 | [Discovery science](https://en.wikipedia.org/wiki/Discovery_science) | 9.92 |
| 3 | 1893 | [Heavy equipment](https://en.wikipedia.org/wiki/Heavy_equipment) | 9.69 |

## Architecture

```text
 Wikipedia ──► crawler ──► data/raw (3,000 HTML pages + metadata.jsonl)
                                │
                                ▼
                 parser (BeautifulSoup, langdetect, text cleaning)
                                │
                                ▼
            SQL Server ──► export_jsonl.py ──► data/processed/parsed_documents.jsonl
                                │
                                ▼  build_index.py
      tokenize ─► remove punctuation ─► case folding ─► stop words ─► Porter stemming
                                │
                                ▼
              data/index/inverted_index.json  +  vocabulary.json
                                │
                                ▼
         retrieval (normal, wildcard) ─► ranking (TF-IDF, BM25 term frequency)
                                │
                                ▼
                 FastAPI backend (/api) ──► React interface
```

The large data files (the crawled pages, the parsed documents and the full index) are published as GitHub
Releases rather than committed. The collection the server reads, `data/serving/` (about 60 MB), is committed, so
Sift runs straight after cloning; see [data/README.md](data/README.md). Searching needs no database.

## Repository structure

```text
Information-Retrieval-System/
├── crawler/                  Breadth-first Wikipedia crawler, robots.txt and page checks (own tests)
├── parser/                   HTML parsing, text cleaning, language detection
├── database/                 SQL Server schema and document storage
├── indexing/                 Tokenizer, preprocessing, positional inverted index
├── ranking/                  TF, IDF, BM25 term frequency, document scores
├── retrieval/                Normal and wildcard search
├── backend/                  FastAPI service for the interface
│   ├── app/                  api/, schemas/, services/, core/
│   └── tests/                API tests on a small built-in collection
├── frontend/                 React 19 + Vite interface with a Three.js archive
│   ├── src/                  pages/, components/, hooks/, stage/, services/, utils/
│   └── tests/                Browser tests (Playwright)
├── scripts/                  Data download, document cleaning, archive map
│   └── checks/               Checks of the parser on the full dataset
├── tests/                    Unit tests of the modules above
├── data/                     serving/ (committed); raw/, processed/, index/ (Releases, see data/README.md)
├── docs/                     Architecture, module guides, screenshots
├── .github/workflows/ci.yml  Tests, lint and build on every push
├── main.py                   Parse the HTML pages and store them in SQL Server
├── export_jsonl.py           Export the stored documents to JSONL
├── build_index.py            Build the inverted index and the vocabulary
└── requirements.txt          Python dependencies of the modules
```

## Getting started

### Prerequisites

* Python 3.11 or newer
* Node.js 22 or newer, to build the interface

### 1. Clone and install

```bash
git clone https://github.com/EntsarMagdey/Information-Retrieval-System.git
cd Information-Retrieval-System

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r backend/requirements.txt
```

`backend/requirements.txt` includes the root `requirements.txt`.

### 2. Get the data (only to rebuild the collection)

`data/serving/` is already in the repository, so the server can run without this step: skip to step 3.
The full data is needed only to rebuild the index or the saved collection.

```bash
python scripts/download_assets.py
```

This downloads the parsed documents, cleans them and builds the index (about 8 minutes the first time). Files
that are already there are kept.

Then save the collection again in the form the server loads in a second or two, instead of about a minute:

```bash
python scripts/build_serving_data.py
```

This writes `data/serving/` (about 60 MB) and checks that it ranks a few hundred searches exactly like the
index it was made from. Run it again whenever the index changes. Without it the server still works, from the
files above.

### 3. Run Sift

```bash
cd frontend
npm install
npm run build
cd ..

python -m uvicorn app.main:app --app-dir backend
```

Open <http://127.0.0.1:8000>. Without `data/serving/`, the page shows a loading screen for about a minute while
the index is read into memory. The API is documented at <http://127.0.0.1:8000/docs>.

For development, run the API with `--reload` and, in `frontend/`, `npm run dev`
(<http://localhost:5173>, which forwards `/api` to port 8000).

### 4. Rebuild the data from the start (optional)

| Step | Command | Guide |
| --- | --- | --- |
| Crawl 3,000 pages | `python -m crawler.crawler` | [crawler/README.md](crawler/README.md) |
| Parse and store them | `python main.py` (needs SQL Server) | [docs/parsing_and_database.md](docs/parsing_and_database.md) |
| Export to JSONL | `python export_jsonl.py` | [docs/parsing_and_database.md](docs/parsing_and_database.md) |
| Clean an older export | `python scripts/clean_documents.py` | [docs/system_architecture.md](docs/system_architecture.md#text-cleaning) |
| Build the index | `python build_index.py` | [docs/indexing.md](docs/indexing.md) |
| Save it for the server | `python scripts/build_serving_data.py` | `backend/app/services/serving.py` |

## The interface

| Page | What it shows |
| --- | --- |
| Home | Every article as a sheet in a 3D archive, similar articles side by side. While you type, matching sheets light up and the best pages step forward. |
| Results | The ranked list beside the printed pages. Each result shows where in the article the query words occur, and its score split per word. |
| Document | The article with every match marked. `n` and `p` move between matches; a strip above the text shows them all. |
| Score | Every number in a score, from the document length to the IDF of each word, in the order of the formula. |
| Index | What the inverted index holds for one word: its stem, its spread over the articles and its posting list. |
| About | A sentence of your own, followed through every preprocessing step. |

Addresses can be bookmarked or shared, for example `/search?q=comput*&mode=wildcard&sort=title`. The full
API contract is in [frontend/README.md](frontend/README.md).

## Method in brief

| Step | Technique | Key choices |
| --- | --- | --- |
| Crawling | Breadth-first search from Wikipedia seed pages | robots.txt respected, English pages only; 160 duplicates and 32 short pages rejected |
| Parsing | BeautifulSoup | Scripts, tables, footnote marks, "[ edit ]" links and closing sections (References, See also ...) removed |
| Tokenizing | Regular expression | Latin letters, accented ones included, and digits |
| Normalising | Case folding, NLTK stop words, Porter stemmer | Accents removed, so "Gödel" and "Godel" meet |
| Index | Positional inverted index | `term → doc_id → {frequency, positions}` |
| Ranking | TF-IDF summed over the query terms | TF = f·(k1+1) / (f + k1·(1 − b + b·len/avglen)), k1 = 1.2, b = 0.75; IDF = ln((N+1)/(DF+1)) + 1 |
| Wildcards | `*` any letters, `?` one letter | Matched against the words of the documents, then their stems are ranked |

Details and the reasons for each choice are in [docs/system_architecture.md](docs/system_architecture.md).

## Quality checks

```bash
python -m unittest discover -s tests     # modules and crawler (116 tests)
cd backend && python -m pytest           # API (53 tests)
cd frontend && npm run lint && npm run build
cd frontend && npm test                  # the interface in a real browser; needs the running server and the data
```

GitHub Actions runs the unit tests, the API tests, the lint and the build on every push and pull request.

## Team

| Member | Responsibility | Main deliverables |
| --- | --- | --- |
| **Asmaa** | Web crawler | `crawler/`: page download, URL and robots.txt checks, 3,000 saved pages |
| **Doha** | HTML parsing and database | `parser/`, `database/`, `main.py`, `export_jsonl.py` ([guide](docs/parsing_and_database.md)) |
| **Mariam** | Tokenization and preprocessing | `indexing/tokenizer.py`, `indexing/preprocessing.py` ([guide](docs/preprocessing.md)) |
| **Islam** | Inverted index | `indexing/inverted_index.py`, `build_index.py` ([guide](docs/indexing.md)) |
| **Esraa** | TF-IDF and ranking | `ranking/`: TF, IDF and document scores |
| **Entsar** | Retrieval and wildcard search | `retrieval/`: normal search, `*` and `?` patterns |
| **Mohamed** | Interface and integration | `frontend/`, `backend/`, `scripts/` |

See [docs/team_contributions.md](docs/team_contributions.md) for the full breakdown.

## Known limits

* A normal search returns documents with any of the query words, not only those with all of them.
* Titles are not weighted above the text, so a broader article can come first: "Distributed artificial
  intelligence" ranks above "Artificial intelligence" for that query.
* Words in scripts other than Latin, such as Greek or Cyrillic, are not indexed.
* Text inside Wikipedia tables is not indexed, because the parser removes tables.
* The index stores positions, but phrase search is not implemented.

## Documentation

* [Project overview](docs/project_overview.md): requirements and how each is met
* [System architecture](docs/system_architecture.md): data flow, ranking, text cleaning, wildcards
* Module guides: [crawler](crawler/README.md), [parsing and database](docs/parsing_and_database.md),
  [preprocessing](docs/preprocessing.md), [inverted index](docs/indexing.md), [interface and API](frontend/README.md)
* [Data files](data/README.md)

## Dataset

The articles come from [English Wikipedia](https://en.wikipedia.org) and are used under the
[Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) licence. Every
document keeps the address of its source page, and the interface links to it.

## License

Copyright (c) 2026 the project team. All rights reserved. The code is public for viewing and evaluation only:
it may not be used, copied, modified or redistributed without written permission. See [LICENSE](LICENSE).
The Wikipedia text keeps its own licence.
