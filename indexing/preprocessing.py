
import string
import unicodedata
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

from indexing.tokenizer import tokenize


stemmer = PorterStemmer()


def get_stop_words():
    """Load English stop words."""
    try:
        return set(stopwords.words("english"))
    except LookupError:
        nltk.download("stopwords", quiet=True)
        return set(stopwords.words("english"))


def remove_punctuation(tokens):
    """Remove punctuation from tokens."""
    return [
        token.translate(str.maketrans("", "", string.punctuation))
        for token in tokens
        if token.translate(str.maketrans("", "", string.punctuation))
    ]


# Letters that have no accent to take off, but an English spelling.
_SPELLED_OUT = str.maketrans({"ß": "ss", "æ": "ae", "œ": "oe", "ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "ı": "i"})


def fold_letters(word):
    """Lowercase a word and write it without accents: "Gödel" -> "godel", "Café" -> "cafe"."""
    word = word.lower()
    if word.isascii():
        return word
    folded = unicodedata.normalize("NFKD", word.translate(_SPELLED_OUT)).encode("ascii", "ignore").decode()
    return folded or word  # a letter without any Latin reading stays as it is


def case_folding(tokens):
    """Convert all tokens to lowercase and remove accents, so that "Gödel" and "Godel" are one word."""
    return [fold_letters(token) for token in tokens]


def remove_stop_words(tokens):
    """Remove English stop words."""
    stop_words = get_stop_words()
    return [word for word in tokens if word not in stop_words]


def stemming(tokens):
    """Apply Porter stemming to tokens."""
    return [stemmer.stem(word) for word in tokens]


def preprocess(text):
    """Apply the complete preprocessing pipeline to text."""
    tokens = tokenize(text)
    tokens = remove_punctuation(tokens)
    tokens = case_folding(tokens)
    tokens = remove_stop_words(tokens)
    tokens = stemming(tokens)

    return tokens


def preprocess_with_positions(text):
    """Preprocess text while preserving original token positions."""
    tokens = tokenize(text)
    tokens = remove_punctuation(tokens)
    tokens = case_folding(tokens)

    stop_words = get_stop_words()

    positioned_tokens = []

    for position, word in enumerate(tokens):
        if word not in stop_words:
            positioned_tokens.append((stemmer.stem(word), position))

    return positioned_tokens
