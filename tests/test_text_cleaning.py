"""Tests for removing Wikipedia's edit links and closing sections."""

import unittest

from parser.text_cleaning import SECTION_END, clean_article_text


class TestTextCleaning(unittest.TestCase):
    def test_edit_links_become_section_ends(self):
        text = "Intro . History [ edit ] Early computers . Uses [ edit ] Many"
        self.assertEqual(clean_article_text(text), f"Intro . History{SECTION_END}Early computers . Uses{SECTION_END}Many")

    def test_closing_sections_are_cut(self):
        text = "Body text . See also [ edit ] Calculator References [ edit ] 1. Smith"
        self.assertEqual(clean_article_text(text), "Body text .")

    def test_a_word_like_references_in_the_text_stays(self):
        text = "The References of the book . History [ edit ] More"
        self.assertTrue(clean_article_text(text).startswith("The References of the book"))

    def test_a_closing_name_heading_an_ordinary_section_stays(self):
        text = "Intro . Sources [ edit ] Foreign [ edit ] Travellers wrote . References [ edit ] 1. Smith"
        self.assertEqual(clean_article_text(text), "Intro . Sources\u2029Foreign\u2029Travellers wrote .")

    def test_pages_without_edit_links(self):
        body = "Computers compute . See also: Structured program theorem is a note. " * 3
        text = body + "Last sentence . See also Computer science education References ↑ Smith"
        self.assertEqual(clean_article_text(text), body + "Last sentence .")

    def test_cleaning_twice_changes_nothing(self):
        once = clean_article_text("A [ edit ] B . Notes [ edit ] C")
        self.assertEqual(clean_article_text(once), once)

    def test_no_text(self):
        self.assertEqual(clean_article_text(None), "")


if __name__ == "__main__":
    unittest.main()
