"""Tests for normal and wildcard retrieval."""

import unittest

from retrieval.normal_search import normal_search
from retrieval.wildcard_search import matching_stems, matching_terms, wildcard_search
from retrieval.retrieval import retrieve_documents


INDEX = {
    "data": {1: {"frequency": 2, "positions": [0, 3]}, 2: {"frequency": 1, "positions": [0]}},
    "mine": {1: {"frequency": 1, "positions": [1]}, 2: {"frequency": 1, "positions": [1]}},
    "computer": {2: {"frequency": 1, "positions": [2]}},
    "comput": {1: {"frequency": 1, "positions": [4]}},
    "testing": {1: {"frequency": 1, "positions": [5]}},
    "text": {2: {"frequency": 1, "positions": [3]}},
}


class TestNormalSearch(unittest.TestCase):
    def test_query_is_preprocessed_and_ranked(self):
        results = normal_search("DATA mining", INDEX, total_documents=2)
        self.assertEqual({row["doc_id"] for row in results}, {1, 2})
        self.assertGreaterEqual(results[0]["score"], results[-1]["score"])

    def test_no_match(self):
        self.assertEqual(normal_search("xyzxyz", INDEX, 2), [])


class TestWildcardSearch(unittest.TestCase):
    def test_prefix_suffix_and_single_character_patterns(self):
        vocabulary = INDEX.keys()
        self.assertEqual(matching_terms("comput*", vocabulary), ["comput", "computer"])
        self.assertEqual(matching_terms("*ing", vocabulary), ["testing"])
        self.assertEqual(matching_terms("te?t", vocabulary), ["text"])

    def test_wildcard_results_are_unique_ranked_documents(self):
        results = wildcard_search("comput*", INDEX, 2, {word: word for word in INDEX})
        self.assertEqual({row["doc_id"] for row in results}, {1, 2})
        self.assertEqual(len(results), 2)

    def test_patterns_match_words_and_rank_their_stems(self):
        vocabulary = {"computer": "comput", "computing": "comput", "testing": "test", "text": "text"}
        self.assertEqual(matching_stems("computer*", vocabulary), ["comput"])
        self.assertEqual(matching_stems("*ing", vocabulary), ["comput", "test"])
        index = {"comput": {1: {"frequency": 1}}, "test": {2: {"frequency": 1}}, "text": {2: {"frequency": 1}}}
        self.assertEqual([row["doc_id"] for row in wildcard_search("computer*", index, 2, vocabulary)], [1])

    def test_public_dispatch(self):
        vocabulary = {word: word for word in INDEX}
        self.assertEqual(
            retrieve_documents("comput*", "wildcard", INDEX, 2, vocabulary),
            wildcard_search("comput*", INDEX, 2, vocabulary),
        )


if __name__ == "__main__":
    unittest.main()
