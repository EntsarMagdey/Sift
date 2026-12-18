
# 🔎 Information Retrieval System

A Python-based Information Retrieval System that collects web documents, processes text, builds an inverted index, and retrieves relevant documents using TF-IDF ranking and wildcard search.

---

## 📌 Project Overview

This project aims to develop a simple search engine that allows users to search through a collection of web documents efficiently.

The system crawls web pages, extracts their content, applies text preprocessing techniques, builds an Inverted Index, and ranks search results based on their relevance to the user's query.

## 🎯 Project Objectives

- Crawl at least 3000 English web documents.
- Extract text content from HTML pages.
- Apply text preprocessing techniques.
- Build an Inverted Index.
- Calculate TF, IDF, and TF-IDF scores.
- Rank documents according to their relevance.
- Support normal and wildcard search queries.
- Display ranked search results with document IDs, URLs, and scores.

---

## ⚙️ System Modules

### 1. Web Crawler
- Crawl web pages from CNN, BBC, or Wikipedia.
- Discover and collect URLs.
- Download HTML documents.
- Store English pages only.
- Avoid duplicate documents.

### 2. Indexing
- HTML Parsing.
- Tokenization.
- Punctuation Removal.
- Case Folding.
- Stop Word Removal.
- Stemming using Porter Stemmer.
- Inverted Index Construction.

### 3. Ranking (Scoring)
- Calculate Term Frequency (TF).
- Calculate Inverse Document Frequency (IDF).
- Calculate TF-IDF weights.
- Calculate document relevance scores.
- Sort documents in descending order of relevance.

### 4. Retrieval
- Accept and preprocess user queries.
- Search the Inverted Index.
- Support normal queries.
- Support wildcard queries:
  - `comput*`
  - `*ing`
  - `te?t`
- Display ranked search results.

---

### Person 2 – HTML Parsing & Database

Implemented the HTML parsing, language detection, and database storage module.

**Implemented Features:**
- Extract document titles from HTML files using BeautifulSoup.
- Extract readable article content.
- Remove unnecessary HTML elements such as scripts, styles, tables, and navigation elements.
- Remove Wikipedia's "[ edit ]" links and the closing sections (See also, Notes, References, External links ...), which are lists rather than article text (`parser/text_cleaning.py`).
- Detect document language using `langdetect`.
- Store parsed documents and metadata in SQL Server.
- Export stored documents into JSON Lines (JSONL) format.

**Main Files:**
- `parser/html_parser.py` – HTML parsing and content extraction.
- `parser/text_cleaning.py` – Removal of edit links and closing sections.
- `parser/language_detector.py` – Language detection and English validation.
- `database/database.py` – SQL Server connection.
- `database/document_repository.py` – Document insertion operations.
- `database/schema.sql` – Database table definition.
- `main.py` – Main document processing and database insertion.
- `export_jsonl.py` – Export documents from SQL Server to JSONL.

**Input:**
- HTML documents stored in `data/raw/`.
- Document metadata stored in `data/raw/metadata.jsonl`.

**Output:**
- Extracted document titles and readable text content.
- Parsed documents stored in the `Documents` table in SQL Server.
- Exported JSONL file: `data/processed/parsed_documents.jsonl`.

**Testing Results:**
- Total HTML documents processed: 3000.
- Successful HTML parsing: 3000.
- Empty content: 0.
- Missing titles: 0.
- Language detection mismatches: 0.
- Documents stored in SQL Server: 3000.
- Documents exported to JSONL: 3000.
- Duplicate document IDs: 0.

All 3000 documents were successfully parsed, validated, stored, and exported.

**Integration with Other Modules:**

- The parsed document content is provided through the `content` field.
- Person 3 uses the document content as input for tokenization and text preprocessing.
- Person 4 uses the preprocessed terms to build the Inverted Index.
- The `doc_id` field is used to identify each document across the system.
- The `url` field can be used to display the original document source in search results.

---

### Person 3 – Tokenization & Text Preprocessing

#### 1. Module Overview

This module is responsible for tokenizing and preprocessing text before it is used in indexing and information retrieval.

The current implementation is English-focused and is designed to work with the project's English Wikipedia dataset.

#### 2. Implemented Features

- Tokenization using Python Regular Expressions.
- Punctuation removal.
- Case Folding (converting tokens to lowercase and removing accents: "Gödel" becomes "godel").
- English Stop Word Removal using NLTK.
- Stemming using the NLTK Porter Stemmer.
- Preservation of original token positions for positional inverted indexing.

#### 3. Main Files

| File | Description |
|---|---|
| `indexing/tokenizer.py` | Splits text into individual tokens. |
| `indexing/preprocessing.py` | Implements the text preprocessing pipeline. |
| `tests/test_preprocessing.py` | Contains unit tests for preprocessing. |

#### 4. Processing Pipeline

The preprocessing pipeline applies the following steps in order:

1. Tokenization.
2. Punctuation Removal.
3. Case Folding.
4. Stop Word Removal.
5. Porter Stemming.

#### 5. Main Functions

| Function | Description | Output |
|---|---|---|
| `tokenize(text)` | Splits text into tokens. | List of tokens |
| `remove_punctuation(tokens)` | Removes punctuation. | Cleaned tokens |
| `case_folding(tokens)` | Converts tokens to lowercase. | Lowercase tokens |
| `remove_stop_words(tokens)` | Removes English stop words. | Filtered tokens |
| `stemming(tokens)` | Applies Porter Stemming. | Stemmed tokens |
| `preprocess(text)` | Applies the complete pipeline. | List of processed terms |
| `preprocess_with_positions(text)` | Processes text while preserving original token positions. | List of (term, position) tuples |

#### 6. Usage Examples

Import the required functions:

```python
from indexing.preprocessing import (
    preprocess,
    preprocess_with_positions
)
```

Example input:

```python
text = "The quick fox is playing in the garden"
```

Using `preprocess()`:

```python
terms = preprocess(text)
print(terms)
```

Output:

```python
['quick', 'fox', 'play', 'garden']
```

Using `preprocess_with_positions()`:

```python
positioned_terms = preprocess_with_positions(text)
print(positioned_terms)
```

Output:

```python
[
    ('quick', 1),
    ('fox', 2),
    ('play', 4),
    ('garden', 7)
]
```

#### 7. Positional Indexing Notes

The `preprocess_with_positions()` function preserves the original token positions before stop word removal.

- Positions are zero-based (starting from 0).
- Stop words are excluded from the output.
- The remaining terms retain their original token positions.
- Positions are based on the token sequence, not character positions.

This function is intended to support the construction of a Positional Inverted Index.

#### 8. Integration Guide

For other project modules:

- Use `preprocess_with_positions()` when processing documents for positional inverted index construction.
- Use `preprocess()` when processing regular search queries.
- Apply the same preprocessing rules to documents and queries to ensure consistent term representation.
- If positional or phrase queries are supported, preserve query positions using `preprocess_with_positions()` as well.

#### 9. Dependencies

The module uses:

- Python Standard Library (`re`, `string`).
- NLTK.
- NLTK English Stop Words corpus.
- NLTK Porter Stemmer.

Install project dependencies using:

```bash
pip install -r requirements.txt
```

The module attempts to download the NLTK Stop Words corpus automatically if it is not available locally.

#### 10. Testing

Run the preprocessing unit tests using:

```bash
python -m unittest tests.test_preprocessing -v
```

**Latest Testing Results:**

- Total tests: 11.
- Passed: 11.
- Failed: 0.

All preprocessing unit tests passed successfully.

#### 11. Current Limitations

- The tokenizer supports Latin letters, accented ones included (é, ö, ñ, ł ...), and digits. Case folding removes the accents, so "Schrödinger" and "Schrodinger" are the same term.
- Words in other scripts, such as Greek or Cyrillic, are not indexed.
- English stop words and Porter Stemming are used.

---

## 🛠️ Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | Main Programming Language |
| Requests | Web Crawling |
| BeautifulSoup | HTML Parsing |
| NLTK | Text Preprocessing |
| SQL Server | Data Storage |
| FastAPI | Search API |
| React, JavaScript, Vite, Tailwind CSS, Three.js | User Interface (Person 7) |
| Git & GitHub | Version Control |

---

## 📂 Project Structure

```text
Information-Retrieval-System/
│
├── crawler/
│
├── data/
│
├── database/
│   ├── __init__.py
│   ├── database.py
│   ├── document_repository.py
│   └── schema.sql
│
├── docs/
├── indexing/
├── backend/                  # FastAPI server for the interface
├── frontend/                 # React interface (Person 7)
│
├── parser/
│   ├── html_parser.py
│   └── language_detector.py
│
├── ranking/
├── retrieval/
├── scripts/                  # data download, archive map
├── tests/
│
├── .gitignore
├── build_index.py
├── config.py
├── export_jsonl.py
├── Indexing_README.md
├── main.py
├── README.md
├── requirements.txt
│
├── test_language.py
├── test_metadata.py
├── test_parser.py
└── test_parser_quality.py
```

---

## 👥 Team Members & Responsibilities

| Member | Responsibility |
|---|---|
| Person 1 | Web Crawler |
| Person 2 | HTML Parsing & Database |
| Person 3 | Tokenization & Preprocessing |
| Person 4 | Inverted Index |
| Person 5 | TF-IDF & Ranking |
| Person 6 | Retrieval & Wildcard Search |
| Person 7 | User Interface & Integration |

---

## 🚀 Installation & Setup

### Prerequisites

Before running the project, make sure you have installed:

- Python 3.
- Microsoft SQL Server.
- SQL Server Management Studio (SSMS) – recommended for database management.
- Microsoft ODBC Driver 18 for SQL Server.

**Note:** The `pyodbc` Python package is installed automatically through `requirements.txt`, but the ODBC Driver 18 must be installed separately.

### 1. Clone the Repository

```bash
git clone https://github.com/EntsarMagdey/Information-Retrieval-System.git
```

### 2. Navigate to the Project Directory

```bash
cd Information-Retrieval-System
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Database Configuration

The project uses Microsoft SQL Server for document storage.

1. Open SQL Server Management Studio (SSMS).
2. Connect to your SQL Server instance using Windows Authentication.
3. Create a database named `IR_System`.
4. Open and execute `database/schema.sql` after selecting the `IR_System` database.
5. Configure the SQL Server instance name using the `IR_SQL_SERVER` environment variable.

For Windows PowerShell:

```powershell
$env:IR_SQL_SERVER = "YOUR_SERVER_NAME"
```

Replace `YOUR_SERVER_NAME` with your local SQL Server instance name.

**Note:** The project uses Windows Authentication and ODBC Driver 18 for SQL Server.

---

## ▶️ Running the Project

### Running Person 2's Module

To process the HTML dataset and store documents in SQL Server:

```bash
python main.py
```

To export the stored documents into JSONL format:

```bash
python export_jsonl.py
```

**Important:**
- Make sure the dataset path is correctly configured before running `main.py`.
- Make sure the `IR_System` database and `Documents` table exist.
- Do not run `main.py` again if the documents have already been inserted into the database, as duplicate insertion is prevented.

---

### Running the Search Interface

The interface is a React app in `frontend/`, served together with the search API by a FastAPI server in `backend/`. It needs Node.js 22 or newer once, to build the interface.

```powershell
pip install -r backend/requirements.txt
python scripts/download_assets.py        # documents and index, skipped when already present

cd frontend
npm install
npm run build
cd ..

python -m uvicorn app.main:app --app-dir backend
```

Open <http://127.0.0.1:8000>. The page shows a loading screen until the index is in memory.

- **Home:** all articles as sheets in one 3D archive, with similar articles next to each other. While you type, matching sheets light up and the best five step forward as printed pages. Drag to turn the archive, click a sheet or a page to open its article.
- **Results:** the ranked list beside the printed pages. Pointing at a result brings its page to the front. The waveform in each result shows where in the article the query words occur: move along it to read the text at that place, and click to open the article there. The score is broken down per word.
- **Document:** the waveform stays in view as a scroll bar. Press `n` and `p` to move between matches, and `/` to search again.

The interface calls this project's own preprocessing, ranking and wildcard matching, so it gives the same results as `retrieval/`.

Setup and the API contract are described in [frontend/README.md](frontend/README.md). For development, run the API with `--reload` and `npm run dev` in `frontend/` (port 5173). API documentation is at `/docs`.

```powershell
pip install -r backend/requirements-dev.txt
cd backend; python -m pytest             # API
cd ../frontend; npm test                 # the interface in a real browser; the server must be running
```

---

## 📊 Expected Search Output

Example query:

```text
Query: Data Mining
```

Best three of 1,482 results:

| Rank | Document ID | Title | URL | Score |
|---|---|---|---|---|
| 1 | 305 | Data mining | <https://en.wikipedia.org/wiki/Data_mining> | 10.50 |
| 2 | 946 | Discovery science | <https://en.wikipedia.org/wiki/Discovery_science> | 9.92 |
| 3 | 1893 | Heavy equipment | <https://en.wikipedia.org/wiki/Heavy_equipment> | 9.69 |

This is real output for the 3000 documents. A score is a sum of TF-IDF weights, one per query word. With raw term frequency, long articles that repeat one query word came first ("Mining" before "Data mining"). Term frequency is now limited and adjusted for document length, as in BM25; see [docs/system_architecture.md](docs/system_architecture.md#ranking).

---

## 🧪 Testing

The system will be tested to verify:

- Web crawling functionality.
- English language filtering.
- Text preprocessing accuracy.
- Inverted Index construction.
- TF-IDF calculations.
- Normal query retrieval.
- Wildcard query retrieval.
- Search result ranking.

---

## 📈 Future Improvements

- Improve search performance.
- Optimize Inverted Index storage.
- Implement efficient wildcard searching.
- Improve search result presentation.
- Add search statistics and performance evaluation.

---

## 📌 Project Status

**Implemented:** crawler, HTML parser, language detection, SQL Server storage, preprocessing, positional inverted index, TF-IDF ranking, and normal and wildcard search. The React user interface and its API are in `frontend/` and `backend/`. Full data flow requires the parsed dataset and a local index.

### Prepare Search Data

Large data files are kept in GitHub Releases rather than committed to the source repository. From the repository root, run:

```powershell
python scripts/download_assets.py
```

This downloads `parsed_documents.jsonl` when it is missing and cleans it (`scripts/clean_documents.py`). The released index was made before the cleaning, so the script then builds the index with `build_index.py` (about 8 minutes), which also writes `data/index/vocabulary.json`. The command is safe to rerun; existing files are kept. Normal search applies the same preprocessing pipeline as indexing. Wildcard search (`comput*`, `*ing`, `te?t`) compares the pattern with the words of the documents in `vocabulary.json`, so `computer*` finds "computers" and `*ing` finds "computing"; the stems of the matching words are then ranked. Search results are ranked by summed TF-IDF with BM25 term frequency and smoothed IDF: `log((N + 1) / (DF + 1)) + 1`.

The search interface uses this data; see [Running the Search Interface](#running-the-search-interface).

Focused checks can be run with `python -m unittest tests.test_preprocessing tests.test_text_cleaning tests.test_indexing tests.test_ranking tests.test_retrieval -v`.

---

## 📚 Academic Project

Information Retrieval Project – 2027

Developed as a collaborative project by a team of 7 members.

---

## 📦 Parsed Documents – Person 2 Deliverable

Person 2 is responsible for HTML Parsing, Language Detection, and Database Storage.

The processed dataset is available as a GitHub Release:

**[Download Parsed Dataset v1.0](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/parsed-data-v1.0)**

### Dataset Details
- Total documents: 3000.
- Format: JSON Lines (JSONL).
- Language: English.
- File name: `parsed_documents.jsonl`.

### Dataset Fields
- `doc_id`
- `url`
- `title`
- `content`
- `language`
- `source`
- `html_file`

### How to Get the Processed Dataset

**Option 1: GitHub Releases**
1. Open the [Parsed Dataset v1.0 Release](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/parsed-data-v1.0).
2. Download `parsed_documents.jsonl` from the Assets section.
3. Place the downloaded file in the project's `data/processed/` directory.

**Option 2: Direct File Transfer**
1. Receive `parsed_documents.jsonl` directly from Person 2 using USB or another file-sharing method.
2. Place the file in the project's `data/processed/` directory.

**Dataset Usage:**

After downloading or receiving the dataset, place `parsed_documents.jsonl` in `data/processed/`.

Each JSONL record represents one parsed document and contains fields such as `doc_id`, `title`, `content`, and `url`.

Other modules can read this file to access the processed documents without repeating HTML parsing or database insertion.

### Important Notes
- The processed dataset is provided through GitHub Releases because of its large file size.
- The dataset is not stored directly in the GitHub repository.
- No need to repeat HTML parsing or database insertion if the processed dataset has already been received.

