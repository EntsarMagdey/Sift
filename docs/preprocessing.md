# Tokenization and text preprocessing (Person 3)

## 1. Module Overview

This module is responsible for tokenizing and preprocessing text before it is used in indexing and information retrieval.

The current implementation is English-focused and is designed to work with the project's English Wikipedia dataset.

## 2. Implemented Features

- Tokenization using Python Regular Expressions.
- Punctuation removal.
- Case Folding (converting tokens to lowercase and removing accents: "Gödel" becomes "godel").
- English Stop Word Removal using NLTK.
- Stemming using the NLTK Porter Stemmer.
- Preservation of original token positions for positional inverted indexing.

## 3. Main Files

| File | Description |
|---|---|
| `indexing/tokenizer.py` | Splits text into individual tokens. |
| `indexing/preprocessing.py` | Implements the text preprocessing pipeline. |
| `tests/test_preprocessing.py` | Contains unit tests for preprocessing. |

## 4. Processing Pipeline

The preprocessing pipeline applies the following steps in order:

1. Tokenization.
2. Punctuation Removal.
3. Case Folding.
4. Stop Word Removal.
5. Porter Stemming.

## 5. Main Functions

| Function | Description | Output |
|---|---|---|
| `tokenize(text)` | Splits text into tokens. | List of tokens |
| `remove_punctuation(tokens)` | Removes punctuation. | Cleaned tokens |
| `case_folding(tokens)` | Converts tokens to lowercase. | Lowercase tokens |
| `remove_stop_words(tokens)` | Removes English stop words. | Filtered tokens |
| `stemming(tokens)` | Applies Porter Stemming. | Stemmed tokens |
| `preprocess(text)` | Applies the complete pipeline. | List of processed terms |
| `preprocess_with_positions(text)` | Processes text while preserving original token positions. | List of (term, position) tuples |

## 6. Usage Examples

Import the required functions:

```python
from indexing.preprocessing import (
    preprocess,
    preprocess_with_positions
)
```

Example input:

```python
text = "The quick fox is playing in the garden"
```

Using `preprocess()`:

```python
terms = preprocess(text)
print(terms)
```

Output:

```python
['quick', 'fox', 'play', 'garden']
```

Using `preprocess_with_positions()`:

```python
positioned_terms = preprocess_with_positions(text)
print(positioned_terms)
```

Output:

```python
[
    ('quick', 1),
    ('fox', 2),
    ('play', 4),
    ('garden', 7)
]
```

## 7. Positional Indexing Notes

The `preprocess_with_positions()` function preserves the original token positions before stop word removal.

- Positions are zero-based (starting from 0).
- Stop words are excluded from the output.
- The remaining terms retain their original token positions.
- Positions are based on the token sequence, not character positions.

This function is intended to support the construction of a Positional Inverted Index.

## 8. Integration Guide

For other project modules:

- Use `preprocess_with_positions()` when processing documents for positional inverted index construction.
- Use `preprocess()` when processing regular search queries.
- Apply the same preprocessing rules to documents and queries to ensure consistent term representation.
- If positional or phrase queries are supported, preserve query positions using `preprocess_with_positions()` as well.

## 9. Dependencies

The module uses:

- Python Standard Library (`re`, `string`).
- NLTK.
- NLTK English Stop Words corpus.
- NLTK Porter Stemmer.

Install project dependencies using:

```bash
pip install -r requirements.txt
```

The module attempts to download the NLTK Stop Words corpus automatically if it is not available locally.

## 10. Testing

Run the preprocessing unit tests using:

```bash
python -m unittest tests.test_preprocessing -v
```

**Latest Testing Results:**

- Total tests: 11.
- Passed: 11.
- Failed: 0.

All preprocessing unit tests passed successfully.

## 11. Current Limitations

- The tokenizer supports Latin letters, accented ones included (é, ö, ñ, ł ...), and digits. Case folding removes the accents, so "Schrödinger" and "Schrodinger" are the same term.
- Words in other scripts, such as Greek or Cyrillic, are not indexed.
- English stop words and Porter Stemming are used.
