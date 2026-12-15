
from langdetect import detect, LangDetectException

def detect_language(text):
    """
    Detect the language of a given text.
    Returns the language code, such as 'en' or 'de'.
    """

    if not text or len(text.strip()) < 20:
        return "unknown"

    try:
        return detect(text)

    except LangDetectException:
        return "unknown"

def is_english(text):
    """
    Check whether the given text is English.
    """

    return detect_language(text) == "en"
