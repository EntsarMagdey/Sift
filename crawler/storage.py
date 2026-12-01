"""
storage.py  -  saving and loading files (NO database here: the database is Person 2's job).

Output layout inside the data folder:
  html/doc_00001.html ...   one raw HTML file per accepted document
  metadata.jsonl            one JSON line per accepted document (the "truth")
  crawler_state.json        checkpoint: queue + visited + counters (for Resume)
  ATTRIBUTION.txt           source + license information
"""

import json
import os

from crawler import config


def ensure_folders(data_folder):
    os.makedirs(os.path.join(data_folder, config.HTML_SUBFOLDER), exist_ok=True)


def write_attribution_file(data_folder):
    """Write the license note once (does not overwrite an existing one)."""
    path = os.path.join(data_folder, config.ATTRIBUTION_FILENAME)
    if os.path.exists(path):
        return

    text = (
        "SOURCE AND LICENSE\n"
        "==================\n"
        "The HTML files in the 'html' folder were downloaded from "
        + config.SOURCE_NAME + " for a university Information Retrieval course project.\n\n"
        "Wikipedia text is available under the " + config.LICENSE_NAME + " license:\n"
        + config.LICENSE_URL + "\n\n"
        "Each document's original article URL is stored in metadata.jsonl ('url').\n"
        "The authors of an article are listed in its page history:\n"
        "  https://en.wikipedia.org/w/index.php?title=<ARTICLE_TITLE>&action=history\n\n"
        "If you reuse this text you must give credit, link to the license, and\n"
        "share adaptations under the same license. Images and other media on\n"
        "Wikipedia pages may have different licenses; this crawler saves HTML only.\n"
    )

    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def save_html_file(data_folder, doc_id, html_text):
    """Save one page. Returns the relative path, e.g. 'html/doc_00001.html'."""
    file_name = "doc_{:05d}.html".format(doc_id)
    full_path = os.path.join(data_folder, config.HTML_SUBFOLDER, file_name)

    # newline="" stops Windows from changing line endings inside the saved HTML
    temp_path = full_path + ".tmp"
    with open(temp_path, "w", encoding="utf-8", newline="") as file:
        file.write(html_text)
    os.replace(temp_path, full_path)

    return config.HTML_SUBFOLDER + "/" + file_name


def read_html_file(data_folder, relative_path):
    full_path = os.path.join(data_folder, relative_path)
    with open(full_path, "r", encoding="utf-8", newline="") as file:
        return file.read()


def file_ends_with_newline(path):
    """True if the file is missing, empty, or its last character is a newline."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return True

    with open(path, "rb") as file:
        file.seek(-1, os.SEEK_END)
        return file.read(1) == b"\n"


def append_metadata(data_folder, record):
    """Add ONE line to metadata.jsonl. A record counts as saved only after this."""
    path = os.path.join(data_folder, config.METADATA_FILENAME)

    # If the last run died in the middle of a line, that line has no newline.
    # Without this fix the NEW record would be glued to the broken line and lost.
    prefix = "" if file_ends_with_newline(path) else "\n"

    with open(path, "a", encoding="utf-8") as file:
        file.write(prefix + json.dumps(record, ensure_ascii=False) + "\n")


def load_metadata(data_folder):
    """Read all accepted-document records. Broken lines (from a crash) are skipped."""
    path = os.path.join(data_folder, config.METADATA_FILENAME)

    if not os.path.exists(path):
        return []

    records = []
    with open(path, "rb") as file:
        for line in file:
            if not line.strip():
                continue
            try:
                record = json.loads(line.decode("utf-8"))
            except ValueError:
                continue   # half-written line, including incomplete UTF-8
            if isinstance(record, dict):
                records.append(record)

    return records


def save_state(data_folder, state):
    """
    Save the checkpoint safely: write a temporary file first, then replace
    the real one. If the program dies mid-write, the old checkpoint stays valid.
    """
    path = os.path.join(data_folder, config.STATE_FILENAME)
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(state, file)

    os.replace(temp_path, path)


def load_state(data_folder):
    """Return the saved checkpoint, or None if missing or damaged."""
    path = os.path.join(data_folder, config.STATE_FILENAME)

    if not os.path.exists(path):
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            state = json.load(file)
    except (ValueError, OSError):
        return None

    if not isinstance(state, dict):
        return None
    for key in ("queue", "visited", "counters"):
        if key not in state:
            return None

    for key in ("queue", "visited"):
        if not isinstance(state[key], list) or not all(isinstance(url, str) for url in state[key]):
            return None
    if not isinstance(state["counters"], dict):
        return None
    return state
