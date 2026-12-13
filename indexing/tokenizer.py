
import re


def tokenize(text):
    """Split text into word tokens."""
    if not isinstance(text, str):
        return []

    return re.findall(r"\b[a-zA-Z0-9]+\b", text)

