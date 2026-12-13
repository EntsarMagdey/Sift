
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
- Detect document language using `langdetect`.
- Store parsed documents and metadata in SQL Server.
- Export stored documents into JSON Lines (JSONL) format.

**Main Files:**
- `parser/html_parser.py` – HTML parsing and content extraction.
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

---

## 🛠️ Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | Main Programming Language |
| Requests | Web Crawling |
| BeautifulSoup | HTML Parsing |
| NLTK | Text Preprocessing |
| SQL Server | Data Storage |
| Streamlit | User Interface |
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
├── interface/
│
├── parser/
│   ├── html_parser.py
│   └── language_detector.py
│
├── ranking/
├── retrieval/
├── tests/
│
├── .gitignore
├── config.py
├── export_jsonl.py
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

After implementing the project modules, run the application using:

```bash
streamlit run interface/app.py
```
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

## 📊 Expected Search Output

Example query:

```text
Query: Data Mining
```

Expected results:

| Rank | Document ID | Score |
|---|---|---|
| 1 | Document 12 | 0.92 |
| 2 | Document 7 | 0.85 |
| 3 | Document 3 | 0.80 |

*The scores above are illustrative examples.*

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

**Under Development – Individual Modules Implemented and Tested; Full System Integration in Progress.**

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

