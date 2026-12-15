"""Tests for TF-IDF and ranking."""

import unittest

from ranking.ranking import rank_documents
from ranking.tf_idf import inverse_document_frequency, term_frequency, tf_idf


class TestTfIdf(unittest.TestCase):
    def test_tf_and_idf(self):
        self.assertEqual(term_frequency(3), 3.0)
        self.assertGreater(inverse_document_frequency(10, 1), inverse_document_frequency(10, 8))
        self.assertEqual(tf_idf(0, 10, 1), 0.0)


class TestRanking(unittest.TestCase):
    def test_scores_and_order(self):
        index = {
            "data": {1: {"frequency": 1, "positions": [0]}, 2: {"frequency": 3, "positions": [0, 1, 2]}},
            "mine": {1: {"frequency": 1, "positions": [1]}},
        }
        results = rank_documents(["data", "mine"], index, total_documents=3)
        self.assertEqual([row["doc_id"] for row in results], [2, 1])
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_empty_query(self):
        self.assertEqual(rank_documents([], {"term": {1: {"frequency": 1}}}), [])


if __name__ == "__main__":
    unittest.main()
