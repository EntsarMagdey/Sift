"""Download the prepared dataset and inverted index from GitHub Releases.

Run from the project root with:
    python scripts/download_assets.py

This keeps large generated files out of Git while giving collaborators one
command to prepare a local search collection.

Documents parsed before the text cleaning (parser/text_cleaning.py) are cleaned here, and the
index is then built again with build_index.py (about 6 minutes), because an index that comes
without data/index/vocabulary.json was made from the uncleaned text.
"""

import http.client
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlsplit


REPOSITORY = "EntsarMagdey/Information-Retrieval-System"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=100"
ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "data" / "processed" / "parsed_documents.jsonl"
INDEX_PATH = ROOT / "data" / "index" / "inverted_index.json"
VOCABULARY_PATH = INDEX_PATH.with_name("vocabulary.json")
USER_AGENT = "IR-System-Assets-Setup/1.0"
RETRIES = 5
_TOKEN = None
_TOKEN_CHECKED = False


def github_token():
    """Use an optional token or Git's saved credential without displaying it."""
    global _TOKEN, _TOKEN_CHECKED
    if _TOKEN_CHECKED:
        return _TOKEN
    _TOKEN_CHECKED = True

    _TOKEN = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if _TOKEN:
        return _TOKEN

    credential_input = (
        "protocol=https\n"
        "host=github.com\n"
        f"path={REPOSITORY}.git\n\n"
    )
    try:
        result = subprocess.run(
            ["git", "credential", "fill"],
            input=credential_input,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if line.startswith("password="):
                    _TOKEN = line.partition("=")[2]
                    break
    except (OSError, subprocess.TimeoutExpired):
        pass
    return _TOKEN


class _KeepTokenOnHost(urllib.request.HTTPRedirectHandler):
    """Drop the token when GitHub redirects a download to its file storage host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and (
            urlsplit(redirected.full_url)[:2] != urlsplit(req.full_url)[:2]
        ):
            redirected.remove_header("Authorization")
        return redirected


def request(url, accept="application/vnd.github+json", start=0):
    """Open a GitHub API URL; ``accept`` selects JSON or the raw file, from byte ``start`` on."""
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if start:
        headers["Range"] = f"bytes={start}-"
    token = github_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        url,
        headers=headers,
    )
    return urllib.request.build_opener(_KeepTokenOnHost).open(req, timeout=60)


def release_assets():
    """Return release asset names mapped to their download URLs."""
    with request(API_URL) as response:
        releases = json.load(response)
    assets = {}
    for release in releases:
        for asset in release.get("assets", []):
            # The API address also works for private repositories; the browser one does not.
            assets.setdefault(asset["name"], asset["url"])
    return assets


def fetch(url, output, name):
    """Add the bytes that ``output`` still lacks. Raises OSError when the connection breaks."""
    start = output.tell()
    with request(url, "application/octet-stream", start) as response:
        if start and response.status != 206:  # the server sends the whole file again
            start = 0
            output.seek(0)
            output.truncate()
        length = int(response.headers.get("Content-Length", 0))
        total = start + length if length else 0
        # read1 hands over what has arrived, so a broken connection loses nothing.
        while chunk := response.read1(1024 * 1024):
            output.write(chunk)
            if total:
                percent = output.tell() * 100 // total
                print(f"\rDownloading {name}: {percent}%", end="", flush=True)
    if output.tell() < total:
        raise OSError(f"download of {name} stopped early ({output.tell()} of {total} bytes)")


def download(url, destination):
    """Download to a temporary file and atomically move it into place.

    A broken connection is picked up where it stopped, until RETRIES attempts in a row bring nothing.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=destination.name + ".", suffix=".part", dir=destination.parent
    )
    try:
        with os.fdopen(fd, "wb") as output:
            failures = 0
            while True:
                before = output.tell()
                try:
                    fetch(url, output, destination.name)
                    break
                except (OSError, http.client.HTTPException) as error:
                    if isinstance(error, urllib.error.HTTPError) and error.code < 500:
                        raise
                    failures = 1 if output.tell() > before else failures + 1
                    if failures >= RETRIES:
                        raise OSError(f"{error}; run the script again") from error
                    print(f"\nConnection lost ({error}). Continuing.")
                    time.sleep(2 * failures)
        print()
        os.replace(temp_name, destination)
    except BaseException:
        try:
            os.remove(temp_name)
        except OSError:
            pass
        raise

def extract_index(zip_path):
    """Extract only the expected index file, regardless of ZIP folder layout."""
    with zipfile.ZipFile(zip_path) as archive:
        members = [
            name for name in archive.namelist()
            if Path(name).name == "inverted_index.json"
        ]
        if len(members) != 1:
            raise ValueError(
                "The index archive must contain exactly one inverted_index.json"
            )
        INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix="inverted_index.", suffix=".part", dir=INDEX_PATH.parent
        )
        try:
            with os.fdopen(fd, "wb") as output, archive.open(members[0]) as source:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
            os.replace(temp_name, INDEX_PATH)
        except BaseException:
            try:
                os.remove(temp_name)
            except OSError:
                pass
            raise


def needs_cleaning(path):
    """Whether the documents still hold Wikipedia's edit links."""
    with open(path, "r", encoding="utf-8") as file:
        return any("[ edit ]" in line for line in file)


def main():
    try:
        assets = release_assets()
        required = {"parsed_documents.jsonl", "inverted_index.zip"}
        missing = required - assets.keys()
        if missing:
            raise RuntimeError(
                "Required release assets were not found: " + ", ".join(sorted(missing))
            )

        if DATASET_PATH.exists():
            print(f"Dataset already exists: {DATASET_PATH.relative_to(ROOT)}")
        else:
            download(assets["parsed_documents.jsonl"], DATASET_PATH)
            print(f"Saved dataset: {DATASET_PATH.relative_to(ROOT)}")

        if needs_cleaning(DATASET_PATH):
            print("Removing edit links and closing sections from the documents.")
            subprocess.run([sys.executable, str(ROOT / "scripts" / "clean_documents.py")], check=True)

        if INDEX_PATH.exists() and VOCABULARY_PATH.exists():
            print(f"Index already exists: {INDEX_PATH.relative_to(ROOT)}")
        elif "vocabulary.json" not in assets:
            # The released index is older than the cleaning, so it is built here instead.
            print("Building the index from the documents (about 6 minutes).")
            subprocess.run([sys.executable, str(ROOT / "build_index.py")], check=True, cwd=ROOT)
        else:
            with tempfile.TemporaryDirectory(prefix="ir-index-") as temp_dir:
                zip_path = Path(temp_dir) / "inverted_index.zip"
                download(assets["inverted_index.zip"], zip_path)
                extract_index(zip_path)
            download(assets["vocabulary.json"], VOCABULARY_PATH)
            print(f"Saved index: {INDEX_PATH.relative_to(ROOT)}")

        print("Search data is ready.")
    except (OSError, ValueError, urllib.error.URLError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Could not prepare search data: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
