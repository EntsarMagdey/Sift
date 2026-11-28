<<<<<<< HEAD
=======

>>>>>>> 9e6bb0e4fe5cfe1f1cb4c304a7c32b6ccd7197e8
# Information Retrieval System

## Project Overview

<<<<<<< HEAD
A Python-based Information Retrieval System that crawls English web pages, processes and indexes documents using an inverted index, ranks results with TF-IDF, and supports normal and wildcard queries.

## Project Requirements

- Crawl at least 3000 English web documents from one of the websites specified in the project brief: CNN, BBC, or Wikipedia.
- Extract text from HTML pages.
- Apply tokenization, punctuation removal, case folding, stop-word removal, and stemming.
- Build an inverted index containing terms, document IDs, frequencies, and positions.
- Calculate TF, IDF, and TF-IDF weights.
- Retrieve and rank documents.
- Support normal and wildcard queries such as `comput*`, `*ing`, and `te?t`.

## System Modules

1. Web Crawler
2. Indexing
3. Ranking
4. Retrieval

## Suggested Technologies

- Python
- Requests
- BeautifulSoup
- NLTK
- SQLite (or another agreed DBMS)
=======
A Python-based Information Retrieval System designed to crawl, process, index, and retrieve web documents efficiently.

The system collects English web pages, builds an Inverted Index, ranks search results using TF-IDF, and supports normal and wildcard search queries.

## Project Objectives

- Crawl at least 3000 English web documents.
- Extract and preprocess text from HTML pages.
- Build an Inverted Index.
- Calculate TF, IDF, and TF-IDF scores.
- Retrieve and rank relevant documents.
- Support normal and wildcard queries.

## System Modules

### 1. Web Crawler

Collects web pages from CNN, BBC, or Wikipedia and stores their content.

### 2. Indexing

- HTML Parsing
- Tokenization
- Punctuation Removal
- Case Folding
- Stop Word Removal
- Stemming
- Inverted Index Construction

### 3. Ranking

Calculates TF, IDF, and TF-IDF weights to rank documents according to their relevance.

### 4. Retrieval

Processes user queries, searches the Inverted Index, supports normal and wildcard queries, and displays ranked results.

## Technologies

- Python
- BeautifulSoup
- Requests
- NLTK
- SQLite / SQL Server
>>>>>>> 9e6bb0e4fe5cfe1f1cb4c304a7c32b6ccd7197e8
- Streamlit

## Project Structure

<<<<<<< HEAD
See the folders in this repository. The implementation is currently a scaffold; modules need to be completed and tested.

## Team Responsibilities

1. Web Crawler
2. HTML Parsing and Database
3. Tokenization and Preprocessing
4. Inverted Index
5. TF-IDF and Ranking
6. Retrieval and Wildcard Search
7. User Interface and Integration

## Setup

Create and activate a Python virtual environment, then install dependencies:

```bash
python -m venv .venv
pip install -r requirements.txt
```

## Run

The application entry point will be:

```bash
streamlit run interface/app.py
```

This command will work after the interface and required modules are implemented.

## Data

Large crawled datasets and generated indexes are intentionally excluded from Git. Keep them locally or use an agreed shared storage location.

## Status

Under development.
=======
    Information-Retrieval-System/
    ├── crawler/
    ├── parser/
    ├── database/
    ├── indexing/
    ├── ranking/
    ├── retrieval/
    ├── interface/
    ├── data/
    ├── tests/
    ├── main.py
    ├── requirements.txt
    └── README.md

## Team Members

1. Person 1 – Web Crawler
2. Person 2 – HTML Parsing & Database
3. Person 3 – Tokenization & Preprocessing
4. Person 4 – Inverted Index
5. Person 5 – TF-IDF & Ranking
6. Person 6 – Retrieval & Wildcard Search
7. Person 7 – User Interface & Integration

## Installation

Clone the repository:

    git clone YOUR_REPOSITORY_URL

Navigate to the project directory:

    cd Information-Retrieval-System

Install dependencies:

    pip install -r requirements.txt

## Running the Project

    streamlit run interface/app.py

## Project Status

Under Development.

## License

For academic and educational purposes.
>>>>>>> 9e6bb0e4fe5cfe1f1cb4c304a7c32b6ccd7197e8
