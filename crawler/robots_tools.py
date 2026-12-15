"""
robots_tools.py  -  read robots.txt and answer: "am I allowed to fetch this URL?"
We use Python's built-in urllib.robotparser.
"""

import math
import re
from urllib.parse import urlsplit, unquote
from urllib.robotparser import RobotFileParser

import requests

from crawler import config


def parse_robots_text(robots_text):
    """Turn the text of robots.txt into a RobotFileParser object."""
    parser = RobotFileParser()
    robots_text = robots_text.lstrip("\ufeff")
    parser.parse(robots_text.splitlines())
    # Older Python robotparser does not reliably support wildcards, end anchors,
    # or fractional delays. Add a conservative deny-only check: never loosen
    # a restriction, even if an Allow exception might otherwise permit a URL.
    groups = []
    agents, rules = [], []
    for line in robots_text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif agents:
            rules.append((key, value))
    if agents:
        groups.append((agents, rules))
    parser.extra_denials = []
    parser.extra_delay = 0.0
    parser.has_groups = bool(groups)
    agent = config.PROJECT_NAME.lower()
    for agents, rules in groups:
        if not any(a == "*" or (a and a.rstrip("*") in agent) for a in agents):
            continue
        for key, value in rules:
            if key == "disallow" and value:
                pattern = unquote(value)
                end = pattern.endswith("$")
                if end:
                    pattern = pattern[:-1]
                pattern = ".*".join(re.escape(part) for part in pattern.split("*"))
                parser.extra_denials.append(re.compile("^" + pattern + ("$" if end else "")))
            elif key in ("crawl-delay", "request-rate"):
                try:
                    if key == "crawl-delay":
                        delay = float(value)
                    else:
                        count, seconds = value.split("/", 1)
                        delay = float(seconds) / float(count)
                    if math.isfinite(delay) and delay >= 0:
                        parser.extra_delay = max(parser.extra_delay, delay)
                except (ValueError, ZeroDivisionError):
                    pass
    return parser


def load_robots(http_get=requests.get):
    """
    Download robots.txt and parse it.
    Returns None if it cannot be loaded -> the crawler must then STOP
    (we never crawl a site whose rules we could not read).
    """
    try:
        response = http_get(
            config.ROBOTS_URL,
            headers={"User-Agent": config.USER_AGENT, "Accept-Encoding": "gzip"},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
            allow_redirects=False,
        )
    except requests.exceptions.RequestException as error:
        print("Could not download robots.txt:", error)
        return None

    if response.status_code != 200:
        print("robots.txt returned status", response.status_code)
        return None

    if response.text.lstrip().startswith("<"):
        print("robots.txt response looks like HTML; stopping.")
        return None
    parser = parse_robots_text(response.text)
    if not parser.has_groups:
        print("robots.txt contains no recognizable groups; stopping.")
        return None
    return parser


def is_allowed(robot_parser, url):
    """True if robots.txt allows our crawler to fetch this URL."""
    # robotparser matches the short product name, not the long User-Agent text
    path = unquote(urlsplit(url).path)
    if any(pattern.search(path) for pattern in robot_parser.extra_denials):
        return False
    return robot_parser.can_fetch(config.PROJECT_NAME, url)


def get_delay(robot_parser):
    """
    The delay we must use between requests:
    the bigger of our own delay and the Crawl-delay from robots.txt (if any).
    """
    robots_delay = robot_parser.crawl_delay(config.PROJECT_NAME)

    return max(config.CRAWL_DELAY_SECONDS, robot_parser.extra_delay, float(robots_delay or 0))
