# Web Crawler

A Python web crawler for collecting English Wikipedia articles as part of the Information Retrieval System project.

The crawler uses Breadth-First Search (BFS) to discover pages and saves accepted documents as HTML files with their metadata.

## Features

- BFS crawling
- English language detection
- URL normalization
- Duplicate URL and content detection
- Robots.txt checks
- Rate limiting and error handling
- Checkpoint and resume support
- Dataset verification

## Files

| File               | Description                        |
| ------------------ | ---------------------------------- |
| config.py          | Crawler settings                   |
| crawler.py         | Main crawling logic                |
| fetcher.py         | Page downloading and retries       |
| url_tools.py       | URL validation and link extraction |
| robots_tools.py    | Robots.txt handling                |
| page_checks.py     | Language and content filtering     |
| storage.py         | Saving HTML and metadata           |
| verify_data.py     | Dataset verification               |
| analyze_dataset.py | Dataset statistics                 |
| run_tests.py       | Test runner                        |
| tests/             | Test cases                         |

## Installation

Run the following commands from the repository root:

```bash
py -m pip install -r requirements.txt
```

To run the tests:

```bash
py -m crawler.run_tests
```

All 71 tests passed successfully after integration into the team repository.

## Dataset

Source: [English Wikipedia](https://en.wikipedia.org/)

The dataset contains 3000 documents from different topics, including computer science, technology, science, history, and geography. All accepted documents passed the English language filter.

Download the dataset from the [Releases section](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/dataset-v1.0).

Extract `Wikipedia_Crawled_Dataset.zip` into `data/raw/`.

The expected folder structure is:

```text
data/
    raw/
        html/
            doc_00001.html
            doc_00002.html
            ...
            doc_03000.html
        metadata.jsonl
        ATTRIBUTION.txt
```

The dataset is stored separately because of its size.

## Crawling Results

| Metric                     | Count |
| -------------------------- | ----: |
| Attempted URLs             |  3192 |
| Downloaded pages           |  3192 |
| Accepted documents         |  3000 |
| Rejected documents         |   192 |
| Duplicate content rejected |   160 |
| Short content rejected     |    32 |
| Failed downloads           |     0 |
| Redirected URLs            |     0 |
| Blocked by robots.txt      |     0 |

## Dataset Verification

```bash
py -m crawler.verify_data --limit 3000
```

Output:

```text
Metadata records: 3000 | Unique IDs: 3000 | Unique URLs: 3000 | Unique hashes: 3000 | HTML files: 3000
PASS - target: 3000
```

## Dataset Statistics

| Metric                        |    Value |
| ----------------------------- | -------: |
| Documents                     |     3000 |
| Read/parse errors             |        0 |
| Total words (approx.)         | 11395341 |
| Average words per document    |   3798.4 |
| Median words per document     |   2579.5 |
| Documents under 100 words     |       36 |
| Documents with 100-499 words  |      353 |
| Documents with 500-1999 words |      866 |
| Documents with 2000+ words    |     1745 |

Optional dataset analysis:

```bash
py -m crawler.analyze_dataset
```

Word counts are based on paragraph text. Some pages contain additional information in lists and tables.

## Metadata

The `metadata.jsonl` file contains one JSON object per document.

| Field                | Description                   |
| -------------------- | ----------------------------- |
| doc_id               | Unique document ID            |
| url                  | Original page URL             |
| html_file            | Relative HTML file path       |
| language             | Detected language             |
| language_probability | Language detection confidence |
| downloaded_at_utc    | Download timestamp in UTC     |
| http_status          | HTTP status code              |
| html_bytes           | HTML file size in bytes       |
| content_hash         | SHA-256 content hash          |
| source               | Website source                |
| license              | Content license               |
| license_url          | License URL                   |

HTML file paths are relative to `data/raw/`.

When extracting and storing the documents in the database, preserve the original document IDs and URLs. Verify that all 3000 documents are successfully imported.

## Notes

- The dataset is complete, so there is no need to crawl the website again.
- Live crawling is disabled by default.
- Any new crawl requires approval, an agreed contact address, and compliance with Wikimedia's crawler policies. Use a separate output directory to protect the existing dataset.
- Language detection is probabilistic.
- The quality analysis flagged 97 documents for review, including short articles, lists, glossaries, and one possible disambiguation page. These are not automatic rejection criteria.
- Dataset verification passed. Integration with the parser and database has not been tested yet.

## Source and License

Wikipedia article text is available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), subject to applicable attribution and licensing requirements.

Keep the original URLs, `ATTRIBUTION.txt`, and applicable license notices with the dataset.
