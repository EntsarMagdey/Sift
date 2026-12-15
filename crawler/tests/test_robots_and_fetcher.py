import unittest

import requests

from crawler import config
from crawler import fetcher
from crawler import robots_tools
from crawler.tests.fake_http import FakeInternet
from crawler.tests.fake_wiki import make_article_html, ROBOTS_TEXT

URL = "https://en.wikipedia.org/wiki/Database"
GOOD_HTML = make_article_html("Database")


class TestRobots(unittest.TestCase):

    def test_allowed_and_blocked_urls(self):
        parser = robots_tools.parse_robots_text(ROBOTS_TEXT)
        self.assertTrue(robots_tools.is_allowed(parser, "https://en.wikipedia.org/wiki/Database"))
        self.assertFalse(robots_tools.is_allowed(parser, "https://en.wikipedia.org/wiki/Special:Random"))
        self.assertFalse(robots_tools.is_allowed(parser, "https://en.wikipedia.org/w/index.php?x=1"))

    def test_our_name_can_be_blocked_specifically(self):
        text = "User-agent: " + config.PROJECT_NAME + "\nDisallow: /\n\nUser-agent: *\nDisallow:\n"
        parser = robots_tools.parse_robots_text(text)
        self.assertFalse(robots_tools.is_allowed(parser, "https://en.wikipedia.org/wiki/Database"))

    def test_crawl_delay_uses_the_bigger_value(self):
        slow = robots_tools.parse_robots_text("User-agent: *\nCrawl-delay: 10\n")
        fast = robots_tools.parse_robots_text("User-agent: *\nCrawl-delay: 1\n")
        none = robots_tools.parse_robots_text("User-agent: *\nDisallow: /w/\n")
        self.assertEqual(robots_tools.get_delay(slow), 10.0)
        self.assertEqual(robots_tools.get_delay(fast), config.CRAWL_DELAY_SECONDS)
        self.assertEqual(robots_tools.get_delay(none), config.CRAWL_DELAY_SECONDS)

    def test_load_robots_success(self):
        web = FakeInternet()
        web.add(config.ROBOTS_URL, ROBOTS_TEXT)
        self.assertIsNotNone(robots_tools.load_robots(web.get))

    def test_load_robots_failure_returns_none(self):
        web = FakeInternet()                       # no reply -> 404
        self.assertIsNone(robots_tools.load_robots(web.get))

        web2 = FakeInternet()
        web2.add_sequence(config.ROBOTS_URL, [requests.exceptions.ConnectionError("down")])
        self.assertIsNone(robots_tools.load_robots(web2.get))


class TestFetchPage(unittest.TestCase):

    def setUp(self):
        self.sleeps = []                      # records every wait instead of really waiting

    def fetch(self, web):
        return fetcher.fetch_page(URL, web.get, self.sleeps.append)

    def test_success(self):
        web = FakeInternet()
        web.add(URL, GOOD_HTML)
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "ok")

    def test_not_found_is_failed_without_retry(self):
        web = FakeInternet()
        web.add(URL, "", status=404)
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(len(web.calls), 1)

    def test_not_html_is_failed(self):
        web = FakeInternet()
        web.add(URL, "{}", headers={"Content-Type": "application/json"})
        self.assertEqual(self.fetch(web)["outcome"], "failed")

    def test_timeout_is_retried_then_succeeds(self):
        web = FakeInternet()
        web.add_sequence(URL, [requests.exceptions.Timeout("slow"),
                               {"status": 200, "text": GOOD_HTML}])
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual(len(web.calls), 2)
        self.assertEqual(len(self.sleeps), 1)

    def test_connection_error_gives_up_after_retries(self):
        web = FakeInternet()
        web.add_sequence(URL, [requests.exceptions.ConnectionError("down")])
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(len(web.calls), config.MAX_RETRIES + 1)

    def test_server_error_is_retried_then_succeeds(self):
        web = FakeInternet()
        web.add_sequence(URL, [{"status": 500}, {"status": 200, "text": GOOD_HTML}])
        self.assertEqual(self.fetch(web)["outcome"], "ok")

    def test_redirect(self):
        web = FakeInternet()
        web.add(URL, "", status=301, headers={"Location": "/wiki/Data"})
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "redirect")
        self.assertEqual(result["redirect_to"], "https://en.wikipedia.org/wiki/Data")

    def test_redirect_without_location_is_failed(self):
        web = FakeInternet()
        web.add(URL, "", status=302)
        self.assertEqual(self.fetch(web)["outcome"], "failed")

    def test_retry_after_is_respected(self):
        web = FakeInternet()
        web.add_sequence(URL, [{"status": 429, "headers": {"Retry-After": "7"}},
                               {"status": 200, "text": GOOD_HTML}])
        result = self.fetch(web)
        self.assertEqual(result["outcome"], "ok")
        self.assertIn(7, self.sleeps)

    def test_very_long_retry_after_stops_safely(self):
        web = FakeInternet()
        web.add(URL, "", status=429, headers={"Retry-After": "3600"})
        self.assertEqual(self.fetch(web)["outcome"], "stop")

    def test_repeated_429_stops_safely(self):
        web = FakeInternet()
        web.add(URL, "", status=429, headers={"Retry-After": "1"})
        self.assertEqual(self.fetch(web)["outcome"], "stop")

    def test_403_stops_safely(self):
        web = FakeInternet()
        web.add(URL, "", status=403)
        self.assertEqual(self.fetch(web)["outcome"], "stop")

    def test_user_agent_is_sent(self):
        seen = {}

        def spy_get(url, headers=None, timeout=None, allow_redirects=False):
            seen["headers"] = headers
            seen["allow_redirects"] = allow_redirects
            return FakeInternet().get(url)

        fetcher.fetch_page(URL, spy_get, self.sleeps.append)
        self.assertEqual(seen["headers"]["User-Agent"], config.USER_AGENT)
        self.assertFalse(seen["allow_redirects"])


if __name__ == "__main__":
    unittest.main()
