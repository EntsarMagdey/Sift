### Person 4 – Inverted Index

#### 1. Module Overview

This module builds the **Inverted Index**, the data structure that maps every term to the documents it appears in. Searching, TF-IDF ranking and wildcard search all depend on it.

It takes the preprocessed terms from Person 3 and produces, for every term and every document containing it:

- `doc_id`
- `frequency` (number of occurrences of the term in the document)
- `positions` (zero-based positions of the term in the document)

#### 2. Implemented Features

- Build a positional inverted index from preprocessed documents.
- Count the term frequency in each document.
- Record every position of each term in each document.
- Save the index to disk so it does not have to be rebuilt on every run.
- Load the saved index and restore `doc_id` values as integers.
- Build the index for the full 3000-document dataset with one command.

#### 3. Main Files

| File                         | Description                                                                  |
| ---------------------------- | ---------------------------------------------------------------------------- |
| `indexing/inverted_index.py` | `build_inverted_index`, `save_index`, `load_index`.                          |
| `build_index.py`             | Reads `parsed_documents.jsonl`, preprocesses it, builds and saves the index. |
| `tests/test_indexing.py`     | Unit tests for building, saving and loading.                                 |

#### 4. Index Structure

```python
{
  "studi": {
    "1": {
      "frequency": 27,
      "positions": [
        0,
        36,
        126,
        849,
        1010,
        1133,
        1451,
        1464,
        1648,
        2237,
        2484,
        2576,
        2618,
        2649,
        2925,
        2940,
        3013,
        3110,
        3223,
        3280,
        3592,
        3754,
        3840,
        3852,
        4727,
        4797,
        4883
      ]
    },
    "2": {
      "frequency": 35,
      "positions": [
        102,
        111,
        617,
        951,
        987,
        1251,
        1320,
        1697,
        1738,
        2561,
        2661,
        3051,
        3476,
        3610,
        3698,
        3702,
        3730,
        3782,
        5406,
        5564,
        6992,
        7025,
        7106,
        7604,
        8709,
        8830,
        9213,
        9701,
        9917,
        11253,
        12431,
        13171,
        14039,
        15148,
        15873
      ]
    }
  }
}
```

`index[term][doc_id]["frequency"]` and `index[term][doc_id]["positions"]`.

#### 5. Main Functions

| Function                          | Description                                                                               |
| --------------------------------- | ----------------------------------------------------------------------------------------- |
| `build_inverted_index(documents)` | Takes `{doc_id: [terms]}` (or `{doc_id: [(term, position), ...]}`) and returns the index. |
| `save_index(index, path=None)`    | Saves the index as JSON. Default path: `data/index/inverted_index.json`.                  |
| `load_index(path=None)`           | Loads the saved index. Returns `{}` if the file does not exist.                           |

#### 6. How to Get the Index

The index file is large, so it is provided through GitHub Releases and is **not stored in the repository**.

**Option 1: Download the ready-made index (recommended, no waiting)**

1. Open the [Inverted Index v1.0 Release](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/inverted-index-v1.0).
2. Download the index file from the Assets section.
3. If it is a zip file, extract it.
4. Place `inverted_index.json` in `data/index/`.

**Option 2: Build it yourself (about 8 minutes)**

1. Download `parsed_documents.jsonl` from the Parsed Dataset release and place it in `data/processed/`.
2. Run:

```bash
python build_index.py
```

The index is saved to `data/index/inverted_index.json`.

Options:

```bash
python build_index.py --input path/to/parsed_documents.jsonl
python build_index.py --compact-positions
```

#### 7. How to Use the Index in Other Modules

```python
from indexing.inverted_index import load_index

index = load_index()                      # load once, then reuse it

postings = index["comput"]                # all documents containing "comput"
df = len(postings)                        # document frequency (for IDF)
tf = postings[5]["frequency"]             # frequency of the term in document 5
positions = postings[5]["positions"]      # positions (for phrase queries)
all_terms = index.keys()                  # all terms (for wildcard search)
```

- Terms in the index are **already stemmed**. Preprocess every query with the same `preprocess()` function from Person 3 before looking it up.
- `doc_id` keys are integers.
- Load the index once at start-up, not on every query.

#### 8. Positional Indexing Notes

`build_index.py` uses `preprocess_with_positions()` by default, as recommended in Person 3's integration guide. Positions are therefore zero-based positions in the **original token sequence, before stop-word removal**. Stop words are not indexed, but they still occupy a position.

Example: `"data mining is data science"` gives positions `[0, 3]` for `data` (`is` occupies position 2).

With `--compact-positions`, positions are counted **after** stop-word removal, so the same example gives `[0, 2]`.

#### 9. Results on the Full Dataset

| Measure                        | Value           |
| ------------------------------ | --------------- |
| Documents indexed              | 3000            |
| Unique terms                   | 191,882         |
| Postings (term-document pairs) | 2,905,476       |
| Index file size                | about 165 MB    |
| Build time                     | about 8 minutes |

These figures are for the cleaned documents (without edit links and closing sections) and the tokenizer that keeps accented words. The first index, made from the uncleaned text, had 340,872 terms and 4,086,687 postings.

The build script reloads the saved file and checks that it is identical to the index in memory.

#### 10. Testing

```bash
python -m unittest tests.test_indexing -v
```

- Total tests: 6.
- Passed: 6.
- Failed: 0.

The tests cover the example in the module specification, frequency and positions, empty input, `(term, position)` input, saving/loading, and a missing index file.

#### 11. Notes and Limitations

- The index file is large and is **not committed to the repository** (`data/index/` is in `.gitignore`). It is provided through GitHub Releases (see section 6). Do not commit it.
- The index is stored as JSON. Loading a file of this size takes time and uses a lot of memory, so load it once.
- The tokenizer keeps numbers and mixed letter-digit tokens, so the vocabulary contains many rare terms such as years and codes. This is a tokenizer behavior, not an index issue.
- Terms are stemmed, so `build_index.py` also saves `data/index/vocabulary.json`: every word as written (lowercase, without accents) with its stem. Wildcard search matches patterns against these words, so `computer*` finds "computer" and "computers", and ranks their stem `comput`.
