import re

# Runs of Latin letters, accented ones included (é, ö, ñ, ł ...), and digits.
# Other scripts, such as Greek or the phonetic alphabet, are not indexed.
BASE = "A-Za-z0-9\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
LATIN = BASE + "\u0300-\u036f"  # with the accents that may follow a letter as separate signs
# A run glued to letters of another script is skipped as a whole, as before.
TOKEN = re.compile(rf"(?<![^\W_])[{BASE}][{LATIN}]*(?![^\W_])")


def tokenize(text):
    """Split text into word tokens. Accents are kept here; case_folding removes them."""
    if not isinstance(text, str):
        return []

    return TOKEN.findall(text)
