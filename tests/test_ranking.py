"""Tests for TF-IDF (with BM25 term frequency) and ranking."""

import unittest

from ranking.ranking import rank_documents
from ranking.scoring import document_lengths
from ranking.tf_idf import inverse_document_frequency, saturated_term_frequency, term_frequency, tf_idf


class TestTfIdf(unittest.TestCase):
    def test_tf_and_idf(self):
        self.assertEqual(term_frequency(3), 3.0)
        self.assertGreater(inverse_document_frequency(10, 1), inverse_document_frequency(10, 8))
        self.assertEqual(tf_idf(0, 10, 1), 0.0)

    def test_repetition_adds_ever_less(self):
        once, twice, often = (saturated_term_frequency(f, 100, 100) for f in (1, 2, 50))
        self.assertLess(twice - once, once)
        self.assertLess(often, 2.2)  # never more than K1 + 1

    def test_long_documents_weigh_a_word_less(self):
        self.assertGreater(saturated_term_frequency(3, 50, 100), saturated_term_frequency(3, 400, 100))


class TestRanking(unittest.TestCase):
    def test_scores_and_order(self):
        index = {
            "data": {1: {"frequency": 1, "positions": [0]}, 2: {"frequency": 3, "positions": [0, 1, 2]}},
            "mine": {1: {"frequency": 1, "positions": [1]}},
        }
        results = rank_documents(["data", "mine"], index, total_documents=3)
        # Document 1 has both query words; document 2 repeats one of them.
        self.assertEqual([row["doc_id"] for row in results], [1, 2])
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_a_short_document_beats_a_long_one_with_the_same_count(self):
        index = {
            "data": {1: {"frequency": 2}, 2: {"frequency": 2}},
            "other": {2: {"frequency": 40}},
        }
        self.assertEqual([row["doc_id"] for row in rank_documents(["data"], index, 2)], [1, 2])

    def test_document_lengths(self):
        index = {"a": {1: {"frequency": 2}, 2: {"frequency": 1}}, "b": {1: {"frequency": 1}}}
        self.assertEqual(document_lengths(index), ({1: 3, 2: 1}, 2.0))

    def test_empty_query(self):
        self.assertEqual(rank_documents([], {"term": {1: {"frequency": 1}}}), [])


if __name__ == "__main__":
    unittest.main()
