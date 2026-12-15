"""Offline, read-only quality review for IR_Crawler reviewed v1.1.
Run from IR_Crawler_final: py analyze_dataset.py
"""

import json
import random
import statistics
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup
from crawler import config
from crawler.page_checks import extract_article_text


def article_title(soup, url):
    heading = soup.find(id="firstHeading")

    if heading:
        title = heading.get_text(" ", strip=True)
        if title:
            return title

    return unquote(urlsplit(url).path.removeprefix("/wiki/")).replace("_", " ")


def analyze(data_folder):
    root = Path(data_folder)
    records = []
    errors = []
    categories = Counter()
    categorized = 0

    with (root / config.METADATA_FILENAME).open(encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)

                if not isinstance(record, dict):
                    raise ValueError("not a JSON object")

                records.append(record)

            except ValueError as error:
                errors.append(f"Metadata line {number}: {error}")

    articles = []
    flags = []

    for index, record in enumerate(records, 1):
        try:
            doc_id = record["doc_id"]
            relative = "html/doc_{:05d}.html".format(doc_id)

            if record["html_file"] != relative:
                raise ValueError("unexpected HTML path")

            html = (root / relative).read_text(encoding="utf-8")
            soup = BeautifulSoup(html, "html.parser")

            text = extract_article_text(soup)
            title = article_title(soup, record["url"])
            words = len(text.split())

            row = (doc_id, title, words, record["url"])
            articles.append(row)

            labels = []

            if len(text) < config.MIN_TEXT_LENGTH:
                labels.append("below crawler text minimum")

            if words < 100:
                labels.append("under 100 whitespace-separated words")

            # Corrected disambiguation check
            if (
                "(disambiguation)" in title.lower()
                or soup.find(id="disambigbox") is not None
                or soup.find("meta", attrs={"property": "mw:PageProp/disambiguation"})
                is not None
            ):
                labels.append("possible disambiguation (heuristic)")

            if title.lower().startswith(
                ("list of ", "index of ", "outline of ", "glossary of ", "timeline of ")
            ):
                labels.append(
                    "list/index/outline/glossary/timeline title (review only)"
                )

            if labels:
                flags.append((row, "; ".join(labels)))

            category_box = soup.find(id="mw-normal-catlinks")

            if category_box:
                names = {
                    a.get_text(" ", strip=True) for a in category_box.select("li a")
                }

                names.discard("")

                if names:
                    categorized += 1
                    categories.update(names)

        except (KeyError, TypeError, ValueError, OSError) as error:
            errors.append(f"Document {record.get('doc_id', '?')}: {error}")

        if index % 250 == 0:
            print(f"Analyzed {index}/{len(records)} records", flush=True)

    print("\n========== DATASET QUALITY REVIEW ==========")
    print("Metadata records:", len(records))
    print("HTML articles analyzed:", len(articles))
    print("Read/parse errors:", len(errors))

    for error in errors[:10]:
        print("ERROR:", error)

    if not articles:
        return 1

    lengths = [row[2] for row in articles]

    print("Mean words:", round(statistics.mean(lengths), 1))
    print("Median words:", statistics.median(lengths))
    print("Total words (approx.):", sum(lengths))

    print("Under 100 words:", sum(n < 100 for n in lengths))
    print("100-499 words:", sum(100 <= n < 500 for n in lengths))
    print("500-1999 words:", sum(500 <= n < 2000 for n in lengths))
    print("2000+ words:", sum(n >= 2000 for n in lengths))

    def show(title, rows):
        print("\n" + title)

        for doc_id, name, words, url in rows:
            print(f"{doc_id:05d} | {words} words | {name} | {url}")

    ordered = sorted(articles, key=lambda row: (row[2], row[0]))

    show("SHORTEST 5", ordered[:5])
    show("LONGEST 5", ordered[-5:][::-1])

    show(
        "RANDOM SAMPLE (seed 42)",
        random.Random(42).sample(articles, min(12, len(articles))),
    )

    print("\nREVIEW FLAGS (not automatic rejection):", len(flags))

    reasons = Counter(reason for _, labels in flags for reason in labels.split("; "))

    for reason, count in reasons.most_common():
        print(count, "|", reason)

    for row, labels in flags[:15]:
        print(f"{row[0]:05d} | {row[1]} | {labels}")

    print("\nVISIBLE WIKIPEDIA CATEGORIES")
    print("Articles with visible categories:", categorized)
    print("Distinct category labels:", len(categories))

    for category, count in categories.most_common(12):
        print(count, "|", category)

    print("\nCategories overlap; " "they are not a definitive subject distribution.")

    print(
        "Word counts use paragraph text and whitespace splitting, "
        "not final IR tokenization."
    )

    print(
        "Flags and random sample require human review; "
        "not an accuracy or language guarantee."
    )

    print("Analysis complete. No dataset files changed.")

    return 1 if errors else 0


if __name__ == "__main__":
    try:
        raise SystemExit(analyze(config.DATA_FOLDER))

    except OSError as error:
        print("ERROR:", error)
        raise SystemExit(1)
