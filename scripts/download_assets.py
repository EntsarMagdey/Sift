"""Download the prepared dataset and inverted index from GitHub Releases.

Run from the project root with:
    python scripts/download_assets.py

This keeps large generated files out of Git while giving collaborators one
command to prepare a local search collection.
"""

import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path


REPOSITORY = "EntsarMagdey/Information-Retrieval-System"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=100"
ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "data" / "processed" / "parsed_documents.jsonl"
INDEX_PATH = ROOT / "data" / "index" / "inverted_index.json"
USER_AGENT = "IR-System-Assets-Setup/1.0"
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


def request(url):
    """Open a GitHub URL with the headers needed for public API/assets."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    token = github_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        url,
        headers=headers,
    )
    return urllib.request.urlopen(req, timeout=60)


def release_assets():
    """Return release asset names mapped to their download URLs."""
    with request(API_URL) as response:
        releases = json.load(response)
    assets = {}
    for release in releases:
        for asset in release.get("assets", []):
            assets.setdefault(asset["name"], asset["browser_download_url"])
    return assets


def download(url, destination):
    """Download to a temporary file and atomically move it into place."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=destination.name + ".", suffix=".part", dir=destination.parent
    )
    os.close(fd)
    try:
        with request(url) as response, open(temp_name, "wb") as output:
            total = int(response.headers.get("Content-Length", 0))
            downloaded = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                downloaded += len(chunk)
                if total:
                    print(
                        f"\rDownloading {destination.name}: "
                        f"{downloaded * 100 // total}%",
                        end="",
                        flush=True,
                    )
        if total:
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

        if INDEX_PATH.exists():
            print(f"Index already exists: {INDEX_PATH.relative_to(ROOT)}")
        else:
            with tempfile.TemporaryDirectory(prefix="ir-index-") as temp_dir:
                zip_path = Path(temp_dir) / "inverted_index.zip"
                download(assets["inverted_index.zip"], zip_path)
                extract_index(zip_path)
            print(f"Saved index: {INDEX_PATH.relative_to(ROOT)}")

        print("Search data is ready.")
    except (OSError, ValueError, urllib.error.URLError, RuntimeError) as error:
        print(f"Could not prepare search data: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
