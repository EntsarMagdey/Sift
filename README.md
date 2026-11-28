# Information Retrieval System

## Project Overview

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
- Streamlit

## Project Structure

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
