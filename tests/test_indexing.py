"""Tests for inverted-index construction and storage."""

import tempfile
import unittest
from pathlib import Path

from indexing.inverted_index import build_inverted_index, load_index, save_index


DOCS = {
    1: ["artifici", "intellig", "chang", "world"],
    2: ["data", "mine", "artifici", "intellig"],
}


class TestBuild(unittest.TestCase):
    def test_example_from_spec(self):
        index = build_inverted_index(DOCS)
        self.assertEqual(index["artifici"][1], {"frequency": 1, "positions": [0]})
        self.assertEqual(index["artifici"][2], {"frequency": 1, "positions": [2]})
        self.assertEqual(index["intellig"][2], {"frequency": 1, "positions": [3]})
        self.assertNotIn(2, index["chang"])

    def test_frequency_and_positions(self):
        index = build_inverted_index({7: ["data", "mine", "data", "scienc"]})
        self.assertEqual(index["data"][7], {"frequency": 2, "positions": [0, 2]})

    def test_empty_inputs(self):
        self.assertEqual(build_inverted_index({}), {})
        self.assertEqual(build_inverted_index({1: []}), {})

    def test_positioned_pairs_input(self):
        index = build_inverted_index({1: [("data", 0), ("scienc", 3)]})
        self.assertEqual(index["scienc"][1], {"frequency": 1, "positions": [3]})


class TestStorage(unittest.TestCase):
    def test_roundtrip_keeps_int_doc_ids(self):
        index = build_inverted_index(DOCS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "index.json"
            save_index(index, path)
            self.assertEqual(load_index(path), index)

    def test_load_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_index(Path(tmp) / "nope.json"), {})


if __name__ == "__main__":
    unittest.main()
