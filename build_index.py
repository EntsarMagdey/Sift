"""Build the inverted index from the parsed documents and save it.

Reads  : data/processed/parsed_documents.jsonl  (made by export_jsonl.py)
Writes : data/index/inverted_index.json

Usage:
    python build_index.py
    python build_index.py --input path/to/parsed_documents.jsonl
    python build_index.py --compact-positions   # positions after stop-word removal
"""

import argparse
import json
import time
from pathlib import Path

from indexing.inverted_index import build_inverted_index, load_index, save_index
from indexing.preprocessing import preprocess, preprocess_with_positions


DEFAULT_INPUT = Path(__file__).parent / "data" / "processed" / "parsed_documents.jsonl"


def load_documents(path, original_positions=True):
    """Read the JSONL file and preprocess every document: {doc_id: tokens}."""
    process = preprocess_with_positions if original_positions else preprocess
    documents = {}

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            documents[record["doc_id"]] = process(record.get("content") or "")

    return documents


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--output", default=None, help="index file (default: data/index/inverted_index.json)")
    parser.add_argument(
        "--compact-positions",
        action="store_true",
        help="count positions after stop-word removal (default: positions in the "
             "original token sequence, as recommended by the preprocessing module)",
    )
    args = parser.parse_args()

    start = time.time()
    documents = load_documents(args.input, not args.compact_positions)
    print(f"Preprocessed {len(documents)} documents")

    index = build_inverted_index(documents)
    path = save_index(index, args.output)

    # Verify that what was saved can be loaded back unchanged.
    if load_index(path) != index:
        raise SystemExit("ERROR: saved index does not match the built index")

    postings = sum(len(docs) for docs in index.values())
    size_mb = Path(path).stat().st_size / 1024 / 1024
    print(f"Terms: {len(index)}")
    print(f"Postings (term-document pairs): {postings}")
    print(f"Saved to: {path} ({size_mb:.1f} MB)")
    print(f"Done in {time.time() - start:.1f}s")


if __name__ == "__main__":
    main()
