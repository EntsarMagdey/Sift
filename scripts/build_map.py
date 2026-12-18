"""Work out which articles stand next to each other in the interface's archive.

Articles that use the same words end up close together. The result is stored in
``backend/app/data/map.json`` and only has to be built again when the collection changes:

    pip install numpy scipy scikit-learn
    python scripts/build_map.py
"""

import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.manifold import TSNE
from sklearn.preprocessing import normalize

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = ROOT / "data" / "processed" / "parsed_documents.jsonl"
INDEX = ROOT / "data" / "index" / "inverted_index.json"
OUTPUT = ROOT / "backend" / "app" / "data" / "map.json"


def main():
    with open(DOCUMENTS, encoding="utf-8") as file:
        ids = sorted(json.loads(line)["doc_id"] for line in file)
    column = {str(doc_id): number for number, doc_id in enumerate(ids)}

    with open(INDEX, encoding="utf-8") as file:
        index = json.load(file)
    terms, rows, columns, weights = [], [], [], []
    for term, postings in index.items():
        # Very rare and very common words say nothing about which articles belong together.
        if not term.isalpha() or not 6 <= len(postings) <= len(ids) * 0.25:
            continue
        rarity = np.log(len(ids) / len(postings))
        for doc_id, posting in postings.items():
            if doc_id in column:
                rows.append(column[doc_id])
                columns.append(len(terms))
                weights.append((1 + np.log(posting["frequency"])) * rarity)
        terms.append(term)
    del index
    matrix = normalize(csr_matrix((weights, (rows, columns)), shape=(len(ids), len(terms))))
    meaning = normalize(TruncatedSVD(80, random_state=7).fit_transform(matrix))
    flat = TSNE(2, perplexity=40, metric="cosine", init="pca", random_state=7).fit_transform(meaning)

    # Even out crowded and empty parts a little, then fit the map into -1..1.
    flat -= np.median(flat, axis=0)
    flat /= np.percentile(np.abs(flat), 99.5, axis=0)
    flat = np.clip(flat, -1, 1)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    places = [[doc_id, round(float(x), 4), round(float(y), 4)] for doc_id, (x, y) in zip(ids, flat)]
    OUTPUT.write_text(json.dumps({"places": places}, separators=(",", ":")), encoding="utf-8")
    print(f"Placed {len(places)} articles in {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()