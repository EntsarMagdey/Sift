import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime

from crawler import config, crawler, fetcher, page_checks, robots_tools, storage, url_tools
from crawler.tests.fake_http import FakeResponse, FakeInternet
from crawler.tests.fake_wiki import build_fake_wikipedia, fake_detector, make_article_html
from crawler.verify_data import verify


class ReviewFixes(unittest.TestCase):
    def test_robots_wildcard_and_fractional_delay(self):
        p = robots_tools.parse_robots_text('User-agent: *\nDisallow: /wiki/*_private$\nCrawl-delay: 7.5\n')
        self.assertFalse(robots_tools.is_allowed(p, 'https://en.wikipedia.org/wiki/Example_private'))
        self.assertTrue(robots_tools.is_allowed(p, 'https://en.wikipedia.org/wiki/Example_public'))
        self.assertEqual(robots_tools.get_delay(p), 7.5)

    def test_robots_html_response_rejected(self):
        web = FakeInternet(); web.add(config.ROBOTS_URL, '<html>error</html>')
        self.assertIsNone(robots_tools.load_robots(web.get))

    def test_http_date_retry_after(self):
        future = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=60), usegmt=True)
        response = FakeResponse('https://en.wikipedia.org', 429, headers={'Retry-After': future})
        self.assertGreaterEqual(fetcher.get_retry_after_seconds(response), 58)

    def test_retry_uses_minimum_delay(self):
        web = FakeInternet(); url = config.SEED_URLS[0]
        web.add_sequence(url, [{'status':429, 'headers':{'Retry-After':'1'}}, {'status':200,'text':'ok'}])
        waits = []
        self.assertEqual(fetcher.fetch_page(url, web.get, waits.append, minimum_delay=9)['outcome'], 'ok')
        self.assertEqual(waits, [9])

    def test_full_hash_not_only_prefix(self):
        prefix = 'English words ' * 300
        a = page_checks.check_page(make_article_html('X', text=prefix+'ending one'), fake_detector)
        b = page_checks.check_page(make_article_html('X', text=prefix+'ending two'), fake_detector)
        self.assertTrue(a['accepted'] and b['accepted'])
        self.assertNotEqual(a['content_hash'], b['content_hash'])

    def test_bad_checkpoint_types(self):
        with tempfile.TemporaryDirectory() as d:
            for state in [None, 123, [], {'queue':None,'visited':[],'counters':{}}]:
                storage.save_state(d,state)
                self.assertIsNone(storage.load_state(d))

    def test_bad_utf8_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/config.METADATA_FILENAME
            p.write_bytes(b'{"doc_id":1}\n\xe2\x82\n{"doc_id":3}\n')
            self.assertEqual(storage.load_metadata(d), [{'doc_id':1},{'doc_id':3}])

    def test_resume_counts_recovered_pages_and_verify(self):
        with tempfile.TemporaryDirectory() as d:
            def run(n):
                return crawler.crawl(n,d,http_get=build_fake_wikipedia().get,sleep_function=lambda _:None,detector=fake_detector,delay_seconds=0)
            run(2)
            old = storage.load_state(d)
            run(4)
            storage.save_state(d,old)
            p = crawler.load_progress(d)
            c = p['counters']
            self.assertEqual(c['accepted'],4)
            self.assertEqual(c['downloaded'],c['accepted']+c['rejected'])
            self.assertEqual(c['attempted'],c['downloaded']+c['failed']+c['redirected'])
            self.assertTrue(verify(d,4,real_language=False))
            (Path(d)/'html/doc_00001.html').unlink()
            self.assertFalse(verify(d,4,real_language=False))
            with self.assertRaises(ValueError):
                crawler.load_progress(d)

    def test_out_of_scope_urls(self):
        for url in ['https://en.wikipedia.org/wiki/../w/index.php','https://en.wikipedia.org/wiki/%2E%2E/w/index.php','https://user@en.wikipedia.org/wiki/Science','https://en.wikipedia.org/wiki/Science?oldid=3','https://en.wikipedia.org/wiki/Book:Example']:
            self.assertFalse(url_tools.is_valid_url(url), url)
