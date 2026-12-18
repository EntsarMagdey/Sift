
import unittest

from indexing.tokenizer import tokenize
from indexing.preprocessing import (
    remove_punctuation,
    case_folding,
    remove_stop_words,
    stemming,
    preprocess,
    preprocess_with_positions,
)

class TestPreprocessing(unittest.TestCase):

    def test_tokenization(self):
        self.assertEqual(
            tokenize("Hello World"),
            ["Hello", "World"]
        )

    def test_accented_words_are_kept(self):
        self.assertEqual(
            tokenize("Kurt Gödel, café, naïve"),
            ["Kurt", "Gödel", "café", "naïve"]
        )

    def test_other_scripts_are_skipped(self):
        self.assertEqual(tokenize("alpha αβγ beta"), ["alpha", "beta"])

    def test_punctuation_removal(self):
        self.assertEqual(
            remove_punctuation(["Hello,", "World!"]),
            ["Hello", "World"]
        )

    def test_case_folding(self):
        self.assertEqual(
            case_folding(["HELLO", "World"]),
            ["hello", "world"]
        )

    def test_case_folding_removes_accents(self):
        self.assertEqual(
            case_folding(["Gödel", "Café", "Straße", "Łódź"]),
            ["godel", "cafe", "strasse", "lodz"]
        )

    def test_accented_and_plain_spellings_meet(self):
        self.assertEqual(preprocess("Schrödinger"), preprocess("Schrodinger"))

    def test_stop_word_removal(self):
        self.assertEqual(
            remove_stop_words(["the", "quick", "and", "fox"]),
            ["quick", "fox"]
        )

    def test_stemming(self):
        self.assertEqual(
            stemming(["playing", "dogs", "running"]),
            ["play", "dog", "run"]
        )

    def test_full_preprocessing(self):
        self.assertEqual(
            preprocess("The QUICK fox is Playing, and the DOGS are running!"),
            ["quick", "fox", "play", "dog", "run"]
        )

    def test_preprocessing_with_positions(self):
        self.assertEqual(
            preprocess_with_positions(
                "The quick fox is playing in the garden"
            ),
            [
                ("quick", 1),
                ("fox", 2),
                ("play", 4),
                ("garden", 7),
            ]
        )
if __name__ == "__main__":
    unittest.main()


