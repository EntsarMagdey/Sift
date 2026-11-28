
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

## 🛠️ Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | Main Programming Language |
| Requests | Web Crawling |
| BeautifulSoup | HTML Parsing |
| NLTK | Text Preprocessing |
| SQLite / SQL Server | Data Storage |
| Streamlit | User Interface |
| Git & GitHub | Version Control |

---

## 📂 Project Structure

```text
Information-Retrieval-System/
│
├── crawler/
├── parser/
├── database/
├── indexing/
├── ranking/
├── retrieval/
├── interface/
├── data/
├── tests/
├── docs/
│
├── main.py
├── config.py
├── requirements.txt
├── .gitignore
└── README.md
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

## ▶️ Running the Project

After implementing the project modules, run the application using:

```bash
streamlit run interface/app.py
```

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

**Under Development**

---

## 📚 Academic Project

Information Retrieval Project – 2027

Developed as a collaborative project by a team of 7 members.
