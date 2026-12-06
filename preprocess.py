"""Text cleaning shared by indexing AND querying (so both sides always match)."""
import re
from functools import lru_cache

from nltk.stem import PorterStemmer

from config import STOPWORDS

_stemmer = PorterStemmer()
_WORD = re.compile(r"[a-z]+")


def words(text: str) -> list[str]:
    """Lowercase alphabetic words (digits and punctuation dropped)."""
    return _WORD.findall(text.lower())


def is_keeper(word: str) -> bool:
    return len(word) > 1 and word not in STOPWORDS


@lru_cache(maxsize=100_000)
def stem(word: str) -> str:
    return _stemmer.stem(word)


def preprocess(text: str) -> list[str]:
    """Full pipeline: lowercase -> tokenize -> drop stopwords -> stem."""
    return [stem(w) for w in words(text) if is_keeper(w)]
