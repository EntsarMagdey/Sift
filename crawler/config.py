"""
config.py  -  ALL the settings of the crawler live in this one file.
"""

# ---------------------------------------------------------------
# 1. Who are we?  (Wikimedia requires a descriptive User-Agent
#    with a name, a version and a way to contact the operator)
# ---------------------------------------------------------------
PROJECT_NAME = "IRCourseCrawlerBot"
PROJECT_VERSION = "1.1"
CONTACT_EMAIL = "PUT_YOUR_REAL_EMAIL_HERE"

USER_AGENT = (
    PROJECT_NAME
    + "/"
    + PROJECT_VERSION
    + " (university IR course project; contact: "
    + CONTACT_EMAIL
    + ")"
)

# ---------------------------------------------------------------
# 2. Safety switch.
#    The crawler REFUSES to touch the real internet while this is False.
# ---------------------------------------------------------------
LIVE_CRAWL_APPROVED = False

# ---------------------------------------------------------------
# 3. Which site do we crawl?
# ---------------------------------------------------------------
ALLOWED_SCHEME = "https"
ALLOWED_DOMAIN = "en.wikipedia.org"
ROBOTS_URL = "https://en.wikipedia.org/robots.txt"

SEED_URLS = [
    "https://en.wikipedia.org/wiki/Computer_science",
    "https://en.wikipedia.org/wiki/Science",
    "https://en.wikipedia.org/wiki/Technology",
    "https://en.wikipedia.org/wiki/History",
    "https://en.wikipedia.org/wiki/Geography",
]

# ---------------------------------------------------------------
# 4. How many documents do we want?
# ---------------------------------------------------------------
TARGET_ACCEPTED_PAGES = 3000

# ---------------------------------------------------------------
# 5. Politeness and error handling
# ---------------------------------------------------------------
# Seconds to wait before EVERY request (~30 requests per minute).
# If robots.txt asks for a longer Crawl-delay we use the longer one.
CRAWL_DELAY_SECONDS = 2.0

REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 2  # extra tries for temporary errors
RETRY_WAIT_SECONDS = 5  # first wait; multiplied on each retry
DEFAULT_RATE_LIMIT_WAIT_SECONDS = 60  # used for HTTP 429 without Retry-After
MAX_RETRY_AFTER_SECONDS = 120  # if the server asks us to wait longer -> stop
MAX_CONSECUTIVE_FAILURES = 10  # 10 failures in a row -> stop safely

# ---------------------------------------------------------------
# 6. Queue and checkpoint
# ---------------------------------------------------------------
MAX_QUEUE_SIZE = 20000  # do not let the queue grow forever
CHECKPOINT_EVERY = 20  # save progress every N attempted pages

# ---------------------------------------------------------------
# 7. Page checks
# ---------------------------------------------------------------
ENGLISH_CODE = "en"
MIN_LANGUAGE_PROBABILITY = 0.90  # langdetect must be at least 90% sure
MIN_TEXT_LENGTH = 300  # shorter article text = stub, rejected
TEXT_SAMPLE_LENGTH = 3000  # characters used for language detection

# ---------------------------------------------------------------
# 8. Output files (everything is saved inside DATA_FOLDER)
# ---------------------------------------------------------------
# ---------------------------------------------------------------
from pathlib import Path

# ---------------------------------------------------------------
DATA_FOLDER = str(Path(__file__).resolve().parent.parent / "data" / "raw")
HTML_SUBFOLDER = "html"
METADATA_FILENAME = "metadata.jsonl"
STATE_FILENAME = "crawler_state.json"
ATTRIBUTION_FILENAME = "ATTRIBUTION.txt"

# ---------------------------------------------------------------
# 9. Source and license information stored with every document
# ---------------------------------------------------------------
SOURCE_NAME = "English Wikipedia (en.wikipedia.org)"
LICENSE_NAME = "CC BY-SA 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"

# ---------------------------------------------------------------
# 10. URL filtering lists
# ---------------------------------------------------------------
# HTTP status codes that mean "go to another URL"
REDIRECT_CODES = (301, 302, 303, 307, 308)

# Wikipedia pages that start with these prefixes are NOT encyclopedia articles
BLOCKED_NAMESPACES = (
    "user:",
    "user talk:",
    "talk:",
    "category:",
    "category talk:",
    "file:",
    "file talk:",
    "image:",
    "image talk:",
    "special:",
    "help:",
    "help talk:",
    "template:",
    "template talk:",
    "wikipedia:",
    "wikipedia talk:",
    "wp:",
    "wt:",
    "project:",
    "project talk:",
    "portal:",
    "portal talk:",
    "draft:",
    "draft talk:",
    "mediawiki:",
    "mediawiki talk:",
    "module:",
    "module talk:",
    "timedtext:",
    "timedtext talk:",
    "topic:",
    "media:",
    "book:",
    "book talk:",
    "gadget:",
    "gadget talk:",
    "gadget definition:",
    "gadget definition talk:",
)
