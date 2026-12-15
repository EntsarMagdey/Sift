import json
import os
import shutil
import tempfile
import unittest

from crawler import config
from crawler import crawler
from crawler import storage
from crawler.tests.fake_wiki import build_fake_wikipedia, fake_detector, make_article_html, BASE
from crawler.tests.fake_http import FakeInternet


class CrawlTestCase(unittest.TestCase):
    """Base class: gives every test a fresh temporary data folder."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.sleeps = []

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def run_crawl(self, target, web=None):
        web = web or build_fake_wikipedia()
        summary = crawler.crawl(target, self.folder, http_get=web.get,
                                sleep_function=self.sleeps.append,
                                detector=fake_detector, delay_seconds=0)
        return web, summary

    def metadata(self):
        return storage.load_metadata(self.folder)


class TestFullFlow(CrawlTestCase):

    def test_stops_when_target_reached(self):
        web, summary = self.run_crawl(4)
        self.assertEqual(summary["stop_reason"], "target reached")
        self.assertEqual(summary["counters"]["accepted"], 4)
        self.assertEqual(len(self.metadata()), 4)

    def test_every_situation_is_handled(self):
        # Target is large, so the crawler runs until the fake site is exhausted.
        web, summary = self.run_crawl(100)
        counters = summary["counters"]
        urls = [r["url"] for r in self.metadata()]

        self.assertEqual(summary["stop_reason"], "queue is empty")
        # Pages that must be accepted
        for title in ("Computer_science", "Database", "Algorithm", "Data_mining",
                      "Information_retrieval", "Statistics"):
            self.assertIn(BASE + "/wiki/" + title, urls)
        # Pages that must NOT be accepted
        for bad in ("Arabic_Page", "Copy_Of_Algorithm", "Tiny_Stub", "Missing_Page", "DB",
                    "Blocked_By_Robots"):
            self.assertNotIn(BASE + "/wiki/" + bad, urls)

        self.assertEqual(counters["rejected_reasons"].get("not_english"), 1)
        self.assertEqual(counters["rejected_reasons"].get("duplicate_content"), 1)
        self.assertEqual(counters["rejected_reasons"].get("too_short"), 1)
        self.assertEqual(counters["failed"], 1)              # Missing_Page (404)
        self.assertEqual(counters["redirected"], 1)          # DB -> Database
        self.assertEqual(counters["blocked_by_robots"], 1)
        self.assertEqual(counters["accepted"], len(urls))
        # attempted = downloaded + failed + redirected
        self.assertEqual(counters["attempted"],
                         counters["downloaded"] + counters["failed"] + counters["redirected"])

    def test_no_url_is_requested_twice(self):
        web, _ = self.run_crawl(100)
        calls = web.article_calls()
        self.assertEqual(len(calls), len(set(calls)))

    def test_robots_blocked_page_is_never_requested(self):
        web, _ = self.run_crawl(100)
        self.assertNotIn(BASE + "/wiki/Blocked_By_Robots", web.calls)

    def test_ignored_links_are_never_requested(self):
        web, _ = self.run_crawl(100)
        for call in web.calls:
            self.assertNotIn("Category:", call)
            self.assertNotIn("User:", call)
            self.assertNotIn("ar.wikipedia.org", call)
            self.assertNotIn("action=edit", call)

    def test_delay_is_applied_before_each_request(self):
        web = build_fake_wikipedia()
        sleeps = []
        crawler.crawl(3, self.folder, http_get=web.get, sleep_function=sleeps.append,
                      detector=fake_detector, delay_seconds=2.5)
        self.assertEqual(sleeps.count(2.5), len(web.article_calls()))

    def test_robots_crawl_delay_is_used(self):
        robots = "User-agent: *\nCrawl-delay: 9\n"
        web = build_fake_wikipedia(robots_text=robots)
        sleeps = []
        crawler.crawl(2, self.folder, http_get=web.get, sleep_function=sleeps.append,
                      detector=fake_detector)           # delay_seconds=None -> read robots.txt
        self.assertIn(9.0, sleeps)

    def test_redirect_target_is_downloaded_once(self):
        web, _ = self.run_crawl(100)
        database_calls = [c for c in web.calls if c == BASE + "/wiki/Database"]
        self.assertEqual(len(database_calls), 1)

    def test_saved_files_and_metadata(self):
        self.run_crawl(3)
        records = self.metadata()
        self.assertEqual([r["doc_id"] for r in records], [1, 2, 3])

        first = records[0]
        for field in ("doc_id", "url", "html_file", "language", "language_probability",
                      "downloaded_at_utc", "http_status", "html_bytes", "content_hash",
                      "source", "license", "license_url"):
            self.assertIn(field, first)

        html = storage.read_html_file(self.folder, first["html_file"])
        self.assertIn("mw-content-text", html)
        self.assertTrue(os.path.exists(os.path.join(self.folder, config.ATTRIBUTION_FILENAME)))

    def test_robots_unavailable_stops_without_crawling(self):
        web = FakeInternet()                      # robots.txt -> 404
        _, summary = self.run_crawl(5, web=web)
        self.assertEqual(summary["stop_reason"], "robots.txt unavailable")
        self.assertEqual(web.article_calls(), [])

    def test_access_restricted_stops_safely_and_keeps_the_url(self):
        web = build_fake_wikipedia()
        web.add(BASE + "/wiki/Computer_science", "", status=403)
        _, summary = self.run_crawl(5, web=web)
        self.assertTrue(summary["stop_reason"].startswith("stopped safely"))
        state = storage.load_state(self.folder)
        self.assertIn(BASE + "/wiki/Computer_science", state["queue"])
        self.assertEqual(summary["counters"]["accepted"], 0)

    def test_too_many_failures_in_a_row_stops(self):
        web = FakeInternet()
        web.add(config.ROBOTS_URL, "User-agent: *\nDisallow:\n")
        # Seeds all return server errors
        for seed in config.SEED_URLS:
            web.add(seed, "", status=404)
        old_value = config.MAX_CONSECUTIVE_FAILURES
        config.MAX_CONSECUTIVE_FAILURES = 3
        try:
            _, summary = self.run_crawl(5, web=web)
        finally:
            config.MAX_CONSECUTIVE_FAILURES = old_value
        # 5 seeds fail; after 3 in a row we stop safely
        self.assertEqual(summary["stop_reason"], "stopped safely: too many failures in a row")


class TestCheckpointAndResume(CrawlTestCase):

    def test_resume_continues_without_duplicates(self):
        self.run_crawl(2)
        first_run_urls = [r["url"] for r in self.metadata()]

        web2 = build_fake_wikipedia()
        _, summary = self.run_crawl(4, web=web2)

        records = self.metadata()
        self.assertEqual(summary["counters"]["accepted"], 4)
        self.assertEqual([r["doc_id"] for r in records], [1, 2, 3, 4])
        urls = [r["url"] for r in records]
        self.assertEqual(len(urls), len(set(urls)))
        # The second run must not download pages saved by the first run again
        for url in first_run_urls:
            self.assertNotIn(url, web2.calls)

    def test_resume_after_old_checkpoint(self):
        """Simulate a crash: the checkpoint file is OLDER than the saved pages."""
        self.run_crawl(2)
        state_path = os.path.join(self.folder, config.STATE_FILENAME)
        with open(state_path, "r", encoding="utf-8") as f:
            old_checkpoint = f.read()

        self.run_crawl(4)                              # saves a newer checkpoint
        with open(state_path, "w", encoding="utf-8") as f:
            f.write(old_checkpoint)                    # ...then we pretend it was lost

        _, summary = self.run_crawl(6)
        records = self.metadata()
        urls = [r["url"] for r in records]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual([r["doc_id"] for r in records], list(range(1, len(records) + 1)))
        self.assertEqual(summary["counters"]["accepted"], len(records))
        self.assertGreater(len(records), 4)

    def test_resume_when_checkpoint_file_is_deleted(self):
        self.run_crawl(3)
        os.remove(os.path.join(self.folder, config.STATE_FILENAME))

        _, summary = self.run_crawl(5)
        records = self.metadata()
        urls = [r["url"] for r in records]
        self.assertEqual(len(urls), 5)
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual([r["doc_id"] for r in records], [1, 2, 3, 4, 5])

    def test_resume_when_checkpoint_file_is_damaged(self):
        self.run_crawl(3)
        with open(os.path.join(self.folder, config.STATE_FILENAME), "w") as f:
            f.write("{ this is not json")

        self.run_crawl(5)
        self.assertEqual(len(self.metadata()), 5)

    def test_half_written_metadata_line_is_ignored(self):
        self.run_crawl(2)
        path = os.path.join(self.folder, config.METADATA_FILENAME)
        with open(path, "a", encoding="utf-8") as f:
            f.write('{"doc_id": 3, "url": "broken')      # crash in the middle of a line

        self.assertEqual(len(self.metadata()), 2)
        self.run_crawl(4)
        ids = [r["doc_id"] for r in self.metadata()]
        self.assertEqual(ids, [1, 2, 3, 4])

    def test_ctrl_c_keeps_the_unfinished_url_and_resume_works(self):
        web = build_fake_wikipedia()
        calls = {"count": 0}

        def sleep_then_interrupt(seconds):
            calls["count"] += 1
            if calls["count"] == 3:          # user presses Ctrl+C during the 3rd wait
                raise KeyboardInterrupt()

        summary = crawler.crawl(10, self.folder, http_get=web.get,
                                sleep_function=sleep_then_interrupt,
                                detector=fake_detector, delay_seconds=0)
        self.assertEqual(summary["stop_reason"], "stopped by user (Ctrl+C)")
        self.assertEqual(summary["counters"]["accepted"], 2)

        # The URL we were about to download must be back in the saved queue
        state = storage.load_state(self.folder)
        self.assertIn(BASE + "/wiki/Algorithm", state["queue"])
        self.assertNotIn(BASE + "/wiki/Algorithm", state["visited"])

        # Resume finishes the job without duplicates
        self.run_crawl(100)
        urls = [r["url"] for r in self.metadata()]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertIn(BASE + "/wiki/Algorithm", urls)

    def test_checkpoint_content(self):
        self.run_crawl(3)
        state = storage.load_state(self.folder)
        self.assertIn("queue", state)
        self.assertIn("visited", state)
        self.assertEqual(state["counters"]["accepted"], 3)
        json.dumps(state)                               # must be valid JSON


class TestLiveGuard(unittest.TestCase):

    def setUp(self):
        self.old = (config.LIVE_CRAWL_APPROVED, config.CONTACT_EMAIL)

    def tearDown(self):
        config.LIVE_CRAWL_APPROVED, config.CONTACT_EMAIL = self.old

    def test_default_config_refuses_live_crawling(self):
        allowed, reason = crawler.check_live_crawl_allowed()
        self.assertFalse(allowed)
        self.assertIn("OFF", reason)

    def test_placeholder_email_is_refused(self):
        config.LIVE_CRAWL_APPROVED = True
        config.CONTACT_EMAIL = "PUT_YOUR_REAL_EMAIL_HERE"
        allowed, reason = crawler.check_live_crawl_allowed()
        self.assertFalse(allowed)
        self.assertIn("CONTACT_EMAIL", reason)

    def test_email_checker(self):
        self.assertTrue(crawler.is_contact_configured("student@university.edu.eg"))
        self.assertFalse(crawler.is_contact_configured("student@example.com"))
        self.assertFalse(crawler.is_contact_configured("not-an-email"))
        self.assertFalse(crawler.is_contact_configured("PUT_YOUR_REAL_EMAIL_HERE"))

    def test_approved_with_real_email_is_allowed(self):
        config.LIVE_CRAWL_APPROVED = True
        config.CONTACT_EMAIL = "student@university.edu.eg"
        self.assertEqual(crawler.check_live_crawl_allowed(), (True, ""))


if __name__ == "__main__":
    unittest.main()
