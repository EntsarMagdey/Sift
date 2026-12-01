"""
crawler.py  -  the main program

Workflow (BFS):
  take URL from the queue -> check robots.txt -> wait (politeness) -> download
  -> check page (article? long enough? English? duplicate?) -> save HTML + metadata
  -> extract links -> add NEW links to the queue -> repeat
  until we have saved the target number of documents.

How to run a small live test from the repository root
(only after approval, see README):
    py -m crawler.crawler --limit 10
"""

import argparse
import os
import datetime
import re
import time
from collections import deque

import requests

from crawler import config
from crawler import fetcher
from crawler import page_checks
from crawler import robots_tools
from crawler import storage
from crawler import url_tools

# =============================================================
# Part 1: progress (counters, queue, visited)
# =============================================================


def make_new_counters():
    return {
        "attempted": 0,  # completed URL outcomes, not individual HTTP retries
        "downloaded": 0,  # got a normal HTML page (HTTP 200)
        "accepted": 0,  # passed ALL checks and was saved
        "rejected": 0,  # downloaded, but failed a check
        "failed": 0,  # no usable page (404, errors, not HTML ...)
        "redirected": 0,  # server redirected us elsewhere
        "blocked_by_robots": 0,  # skipped because robots.txt says no
        "rejected_reasons": {},  # e.g. {"not_english": 3, "duplicate_content": 1}
    }


def add_links_to_queue(links, progress):
    """Put links we have never seen into the queue. Returns how many were added."""
    added = 0

    for link in links:
        if len(progress["queue"]) >= config.MAX_QUEUE_SIZE:
            break
        if link in progress["visited"] or link in progress["queued"]:
            continue

        progress["queue"].append(link)
        progress["queued"].add(link)
        added += 1

    return added


def load_progress(data_folder):
    """
    Start fresh or Resume.

    metadata.jsonl is the TRUTH about what was accepted, because it is written
    right after each page. The checkpoint file is only saved every few pages,
    so after a crash it may be a little old. We therefore fix it using metadata.
    """
    saved_state = storage.load_state(data_folder)
    records = storage.load_metadata(data_folder)

    progress = {
        "queue": deque(),
        "queued": set(),
        "visited": set(),
        "counters": make_new_counters(),
        "content_hashes": set(),
        "next_doc_id": 1,
    }

    if saved_state is not None:
        progress["queue"] = deque(saved_state["queue"])
        progress["queued"] = set(saved_state["queue"])
        progress["visited"] = set(saved_state["visited"])
        previous = saved_state["counters"]
        for key, default in make_new_counters().items():
            value = previous.get(key, default)
            if key == "rejected_reasons":
                if isinstance(value, dict) and all(
                    type(v) is int and v >= 0 for v in value.values()
                ):
                    progress["counters"][key] = value
            elif type(value) is int and value >= 0:
                progress["counters"][key] = value
        print("Resuming from checkpoint.")
    elif records:
        print("Checkpoint missing/damaged: rebuilding from saved pages.")
    else:
        print("Starting a new crawl.")

    # Fresh start: begin with the seed URLs
    if saved_state is None:
        seeds = [url_tools.normalize_url(seed) for seed in config.SEED_URLS]
        add_links_to_queue(
            [seed for seed in seeds if seed and url_tools.is_valid_url(seed)], progress
        )

    # Fail rather than count missing/corrupt data as accepted.
    ids, urls, hashes = set(), set(), set()
    for r in records:
        if (
            type(r.get("doc_id")) is not int
            or r["doc_id"] < 1
            or not isinstance(r.get("url"), str)
            or not url_tools.is_valid_url(r["url"])
            or not isinstance(r.get("content_hash"), str)
            or len(r["content_hash"]) != 64
            or r.get("language") != config.ENGLISH_CODE
            or r.get("html_file") != "html/doc_{:05d}.html".format(r["doc_id"])
        ):
            raise ValueError("Invalid metadata record; check data before resuming")
        path = os.path.join(data_folder, r["html_file"])
        if not os.path.isfile(path) or os.path.getsize(path) != r.get("html_bytes"):
            raise ValueError("Missing or incomplete HTML: " + path)
        if r["doc_id"] in ids or r["url"] in urls or r["content_hash"] in hashes:
            raise ValueError("Duplicate saved record; check data before resuming")
        ids.add(r["doc_id"])
        urls.add(r["url"])
        hashes.add(r["content_hash"])

    # Accepted documents saved AFTER the last checkpoint: their links are not
    # in the saved queue yet, so we read them again from the saved HTML files.
    pages_after_checkpoint = [r for r in records if r["url"] not in progress["visited"]]

    for record in records:
        progress["visited"].add(record["url"])
        progress["content_hashes"].add(record["content_hash"])

    for record in pages_after_checkpoint:
        try:
            html_text = storage.read_html_file(data_folder, record["html_file"])
        except OSError:
            continue
        links = url_tools.extract_links(html_text, record["url"])
        add_links_to_queue(links, progress)

    if records:
        progress["next_doc_id"] = max(r["doc_id"] for r in records) + 1

    # Remove accepted/invalid/stale entries from the saved queue.
    pending = deque()
    seen = set()
    for raw in progress["queue"]:
        url = url_tools.normalize_url(raw)
        if (
            url
            and url_tools.is_valid_url(url)
            and url not in progress["visited"]
            and url not in seen
        ):
            pending.append(url)
            seen.add(url)
    progress["queue"] = pending
    progress["queued"] = seen
    counters = progress["counters"]
    counters["accepted"] = len(records)
    counters["downloaded"] = counters["accepted"] + counters["rejected"]
    counters["attempted"] = (
        counters["downloaded"] + counters["failed"] + counters["redirected"]
    )
    return progress


def save_checkpoint(data_folder, progress):
    state = {
        "queue": list(progress["queue"]),
        "visited": sorted(progress["visited"]),
        "counters": progress["counters"],
    }
    storage.save_state(data_folder, state)


# =============================================================
# Part 2: handling one downloaded page
# =============================================================


def reject_page(progress, reason):
    counters = progress["counters"]
    counters["rejected"] += 1
    counters["rejected_reasons"][reason] = (
        counters["rejected_reasons"].get(reason, 0) + 1
    )


def process_downloaded_page(url, response, progress, data_folder, detector):
    """Check the page; if it is good, save it and collect its links."""
    counters = progress["counters"]
    counters["downloaded"] += 1

    html_text = response.text
    check = page_checks.check_page(html_text, detector)

    if not check["accepted"]:
        reject_page(progress, check["reason"])
        print("  rejected (" + check["reason"] + "):", url)
        return

    # Duplicate ARTICLE check: same text under a different URL
    if check["content_hash"] in progress["content_hashes"]:
        reject_page(progress, "duplicate_content")
        print("  rejected (duplicate_content):", url)
        return

    # ---- Accepted: save the HTML first, then the metadata line ----
    doc_id = progress["next_doc_id"]
    html_path = storage.save_html_file(data_folder, doc_id, html_text)

    record = {
        "doc_id": doc_id,
        "url": url,
        "html_file": html_path,
        "language": check["language"],
        "language_probability": check["language_probability"],
        "downloaded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        ),
        "http_status": response.status_code,
        "html_bytes": len(html_text.encode("utf-8")),
        "content_hash": check["content_hash"],
        "source": config.SOURCE_NAME,
        "license": config.LICENSE_NAME,
        "license_url": config.LICENSE_URL,
    }
    storage.append_metadata(data_folder, record)

    progress["content_hashes"].add(check["content_hash"])
    progress["next_doc_id"] += 1
    counters["accepted"] += 1

    new_links = url_tools.extract_links(html_text, url)
    added = add_links_to_queue(new_links, progress)

    print(
        "  ACCEPTED doc_" + str(doc_id).zfill(5),
        "| links found:",
        len(new_links),
        "| new in queue:",
        added,
    )


# =============================================================
# Part 3: the main crawl
# =============================================================


def put_back(url, progress):
    """Return an unfinished URL to the FRONT of the queue so Resume retries it."""
    progress["visited"].discard(url)
    progress["queue"].appendleft(url)
    progress["queued"].add(url)


def crawl(
    target_count,
    data_folder,
    http_get=requests.get,
    sleep_function=time.sleep,
    detector=page_checks.detect_language,
    delay_seconds=None,
):
    """
    Run the crawler until `target_count` documents are saved (or it must stop).
    Everything that touches the outside world is a parameter so tests can fake it.
    Returns a summary dictionary.
    """
    if http_get is requests.get:
        allowed, reason = check_live_crawl_allowed()
        if not allowed:
            raise ValueError(reason)
        if delay_seconds is not None:
            raise ValueError("Do not override the live robots delay")
    storage.ensure_folders(data_folder)
    storage.write_attribution_file(data_folder)

    # 1. robots.txt first. No rules = no crawling.
    robot_parser = robots_tools.load_robots(http_get)
    if robot_parser is None:
        print("Stopping: robots.txt could not be read.")
        return {
            "stop_reason": "robots.txt unavailable",
            "counters": make_new_counters(),
        }

    if delay_seconds is None:
        delay_seconds = robots_tools.get_delay(robot_parser)
    print("Delay between requests:", delay_seconds, "seconds")

    # 2. Start fresh or resume
    progress = load_progress(data_folder)
    counters = progress["counters"]

    stop_reason = "target reached"
    failures_in_a_row = 0
    current_url = None
    counters_before_page = None

    try:
        while counters["accepted"] < target_count:

            if not progress["queue"]:
                stop_reason = "queue is empty"
                break

            current_url = progress["queue"].popleft()
            progress["queued"].discard(current_url)

            if current_url in progress["visited"]:
                current_url = None
                continue

            # robots.txt check for every single URL
            if not robots_tools.is_allowed(robot_parser, current_url):
                counters["blocked_by_robots"] += 1
                progress["visited"].add(current_url)
                current_url = None
                continue

            progress["visited"].add(current_url)
            counters_before_page = dict(counters)
            counters_before_page["rejected_reasons"] = dict(
                counters["rejected_reasons"]
            )

            print(
                "[" + str(counters["accepted"]) + "/" + str(target_count) + "]",
                current_url,
            )

            # Politeness delay BEFORE every request
            sleep_function(delay_seconds)

            result = fetcher.fetch_page(
                current_url, http_get, sleep_function, minimum_delay=delay_seconds
            )
            outcome = result["outcome"]

            # Access restricted: stop safely, keep this URL for the next run
            if outcome == "stop":
                put_back(current_url, progress)
                current_url = None
                stop_reason = "stopped safely: " + result["message"]
                break

            counters["attempted"] += 1

            if outcome == "failed":
                counters["failed"] += 1
                failures_in_a_row += 1
                print("  failed:", result["message"])

                if failures_in_a_row >= config.MAX_CONSECUTIVE_FAILURES:
                    stop_reason = "stopped safely: too many failures in a row"
                    current_url = None
                    break

            elif outcome == "redirect":
                failures_in_a_row = 0
                counters["redirected"] += 1
                target = url_tools.normalize_url(result["redirect_to"])
                print("  redirect ->", target)

                if target is not None and url_tools.is_valid_url(target):
                    if (
                        target not in progress["visited"]
                        and target not in progress["queued"]
                    ):
                        progress["queue"].appendleft(target)  # visit it next
                        progress["queued"].add(target)

            else:  # outcome == "ok"
                failures_in_a_row = 0
                process_downloaded_page(
                    current_url, result["response"], progress, data_folder, detector
                )

            current_url = None

            # Save progress every few pages
            if counters["attempted"] % config.CHECKPOINT_EVERY == 0:
                save_checkpoint(data_folder, progress)

    except KeyboardInterrupt:
        # Ctrl+C: the user stopped us. Do not lose the page we were working on.
        if current_url is not None:
            put_back(current_url, progress)
            if counters_before_page is not None:
                counters.clear()
                counters.update(counters_before_page)
        stop_reason = "stopped by user (Ctrl+C)"

    # Always save a final checkpoint so Resume works
    save_checkpoint(data_folder, progress)

    print_summary(counters, stop_reason)
    return {"stop_reason": stop_reason, "counters": counters}


def print_summary(counters, stop_reason):
    print("")
    print("========== SUMMARY ==========")
    print("Stop reason       :", stop_reason)
    print("Attempted         :", counters["attempted"])
    print("Downloaded        :", counters["downloaded"])
    print("Accepted (saved)  :", counters["accepted"])
    print("Rejected          :", counters["rejected"], counters["rejected_reasons"])
    print("Failed            :", counters["failed"])
    print("Redirected        :", counters["redirected"])
    print("Blocked by robots :", counters["blocked_by_robots"])
    print("=============================")


# =============================================================
# Part 4: safety guard + command line
# =============================================================


def is_contact_configured(email):
    """True only for a real-looking email (not the placeholder)."""
    if "PUT_YOUR" in email.upper() or email.lower().endswith("@example.com"):
        return False
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def check_live_crawl_allowed():
    """Returns (True, "") if we may touch the real website, else (False, reason)."""
    if not config.LIVE_CRAWL_APPROVED:
        return False, (
            "Live crawling is switched OFF. Set LIVE_CRAWL_APPROVED = True "
            "in config.py only after your team/doctor approved the test."
        )

    if not is_contact_configured(config.CONTACT_EMAIL):
        return False, (
            "Set a real CONTACT_EMAIL in config.py. Wikimedia requires a "
            "User-Agent with a way to contact you."
        )

    return True, ""


def main():
    parser = argparse.ArgumentParser(description="IR course Wikipedia crawler")
    parser.add_argument(
        "--limit",
        type=int,
        help="stop after this many accepted pages (use a small number for a test)",
    )
    args = parser.parse_args()

    allowed, reason = check_live_crawl_allowed()
    if not allowed:
        print(reason)
        return

    if args.limit is not None and not 1 <= args.limit <= config.TARGET_ACCEPTED_PAGES:
        parser.error(
            "--limit must be between 1 and " + str(config.TARGET_ACCEPTED_PAGES)
        )

    # Verify the real language detector before making any network request.
    try:
        page_checks.detect_language(
            "This is a short English sentence used to check that the language detector is installed and working."
        )
    except RuntimeError as error:
        print(error)
        return

    if args.limit is None:
        target = config.TARGET_ACCEPTED_PAGES
        answer = input(
            "This will crawl up to "
            + str(target)
            + " accepted pages. Type YES to continue: "
        )
        if answer.strip() != "YES":
            print("Cancelled.")
            return
    else:
        target = args.limit

    try:
        summary = crawl(target, config.DATA_FOLDER)
        if summary["stop_reason"] != "target reached":
            raise SystemExit(1)
    except (OSError, ValueError) as error:
        print("Stopped: storage/data error:", error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
