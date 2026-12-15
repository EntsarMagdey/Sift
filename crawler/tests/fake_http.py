"""
fake_http.py  -  a PRETEND internet for tests.

FakeInternet.get() has the same shape as requests.get(), so we can hand it to
the crawler instead. Nothing here ever touches the real network.
"""


class FakeResponse:
    """Looks like the object requests.get() returns."""

    def __init__(self, url, status_code=200, text="", headers=None):
        self.url = url
        self.status_code = status_code
        self.text = text
        self.headers = {"Content-Type": "text/html; charset=UTF-8"}
        if headers:
            self.headers.update(headers)


class FakeInternet:
    def __init__(self):
        self.replies = {}   # url -> list of replies (last one repeats)
        self.calls = []     # every URL that was requested, in order

    def add(self, url, text="", status=200, headers=None):
        """Register ONE reply for a URL."""
        self.replies[url] = [{"status": status, "text": text, "headers": headers}]

    def add_sequence(self, url, replies):
        """
        Register several replies in order (the last one repeats forever).
        Each reply is a dict {"status":..,"text":..,"headers":..}
        or an Exception object (it will be raised, like a real network error).
        """
        self.replies[url] = list(replies)

    def get(self, url, headers=None, timeout=None, allow_redirects=False):
        self.calls.append(url)

        if url not in self.replies:
            return FakeResponse(url, status_code=404, text="not found")

        reply_list = self.replies[url]
        reply = reply_list[0] if len(reply_list) == 1 else reply_list.pop(0)

        if isinstance(reply, Exception):
            raise reply

        return FakeResponse(url, reply["status"], reply.get("text", ""), reply.get("headers"))

    def article_calls(self):
        """Requested URLs except robots.txt."""
        return [url for url in self.calls if not url.endswith("/robots.txt")]
