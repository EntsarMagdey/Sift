
# Information Retrieval System

## Project Overview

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
- Streamlit

## Project Structure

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
