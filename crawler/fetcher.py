"""
fetcher.py  -  download ONE page and handle everything that can go wrong.

fetch_page() never crashes. It always returns a dictionary:
  outcome : "ok"       -> we got an HTML page (see "response")
            "redirect" -> server says go to another URL (see "redirect_to")
            "failed"   -> this page failed, but we can continue with others
            "stop"     -> access is restricted / we are rate limited:
                          the whole crawler must stop safely
  response, redirect_to, message
"""

import time
import math
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import requests

from crawler import config


def make_result(outcome, response=None, redirect_to=None, message=""):
    return {
        "outcome": outcome,
        "response": response,
        "redirect_to": redirect_to,
        "message": message,
    }


def get_retry_after_seconds(response):
    """Read Retry-After as seconds or an HTTP date."""
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    value = value.strip()
    if value.isascii() and value.isdecimal():
        try:
            return int(value)
        except ValueError:
            return config.MAX_RETRY_AFTER_SECONDS + 1
    try:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return max(0, math.ceil((date - datetime.now(timezone.utc)).total_seconds()))
    except (ValueError, TypeError, OverflowError):
        return None


def fetch_page(url, http_get=requests.get, sleep_function=time.sleep, minimum_delay=None):
    """
    Download `url`. `http_get` and `sleep_function` can be replaced in tests
    so tests run instantly and never touch the real internet.
    """
    if minimum_delay is None:
        minimum_delay = config.CRAWL_DELAY_SECONDS
    attempts = 0

    while True:
        attempts += 1

        # ---- 1. Send the request --------------------------------------
        try:
            response = http_get(
                url,
                headers={"User-Agent": config.USER_AGENT, "Accept-Encoding": "gzip"},
                timeout=config.REQUEST_TIMEOUT_SECONDS,
                allow_redirects=False,   # we handle redirects ourselves
            )
        except requests.exceptions.RequestException as error:
            # timeout, connection error, DNS error ...
            if attempts <= config.MAX_RETRIES:
                sleep_function(max(minimum_delay, config.RETRY_WAIT_SECONDS * attempts))
                continue
            return make_result("failed", message="network error: " + str(error))

        code = response.status_code

        # ---- 2. Success -------------------------------------------------
        if code == 200:
            content_type = response.headers.get("Content-Type", "").lower()
            if not content_type.startswith("text/html"):
                return make_result("failed", message="not HTML: " + content_type)
            return make_result("ok", response=response)

        # ---- 3. Redirect -----------------------------------------------
        if code in config.REDIRECT_CODES:
            location = response.headers.get("Location")
            if not location:
                return make_result("failed", message="redirect without Location")
            try:
                target = urljoin(url, location)
            except ValueError:
                return make_result("failed", message="invalid redirect Location")
            return make_result(
                "redirect",
                redirect_to=target,
                message="HTTP " + str(code),
            )

        # ---- 4. Access restricted -> stop everything --------------------
        if code in (401, 403, 451):
            return make_result("stop", message="HTTP " + str(code) + ": access is restricted")

        # ---- 5. Too many requests (429) or busy server with Retry-After -
        retry_after = get_retry_after_seconds(response)

        if code == 429 or (code == 503 and response.headers.get("Retry-After") is not None):
            if retry_after is None:
                retry_after = config.DEFAULT_RATE_LIMIT_WAIT_SECONDS

            if retry_after > config.MAX_RETRY_AFTER_SECONDS:
                return make_result(
                    "stop",
                    message="server asked to wait " + str(retry_after) + "s (too long)",
                )

            if attempts > config.MAX_RETRIES:
                return make_result("stop", message="still rate limited after retries; wait at least " + str(retry_after) + "s and review policy before restarting")

            sleep_function(max(minimum_delay, retry_after))   # respect Retry-After and robots delay
            continue

        # ---- 6. Page does not exist -------------------------------------
        if code in (404, 410):
            return make_result("failed", message="HTTP " + str(code) + " not found")

        # ---- 7. Temporary server errors (500, 502, 503 ...) -------------
        if 500 <= code < 600:
            if attempts <= config.MAX_RETRIES:
                sleep_function(max(minimum_delay, config.RETRY_WAIT_SECONDS * attempts))
                continue
            return make_result("failed", message="HTTP " + str(code) + " server error")

        # ---- 8. Anything else -------------------------------------------
        return make_result("failed", message="unexpected HTTP " + str(code))
