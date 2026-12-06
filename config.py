"""Central settings: paths, ranking parameters and stopwords."""
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
PDF_DIR = DATA_DIR / "pdfs"        # put your LHC PDFs here
TEXT_DIR = DATA_DIR / "texts"      # extracted plain text (one .txt per PDF)
INDEX_PATH = DATA_DIR / "index.pkl"

# PDF extraction
MIN_TEXT_CHARS = 50                # fewer characters than this => treat page as scanned
OCR_LANG = "eng"                   # use "eng+urd" if your PDFs contain Urdu

# BM25 parameters
BM25_K1 = 1.5
BM25_B = 0.75

STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any",
    "are", "as", "at", "be", "because", "been", "before", "being", "below", "between",
    "both", "but", "by", "can", "did", "do", "does", "doing", "down", "during", "each",
    "few", "for", "from", "further", "had", "has", "have", "having", "he", "her", "here",
    "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "me", "more",
    "most", "my", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other",
    "our", "out", "over", "own", "same", "she", "should", "so", "some", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "we", "were", "what",
    "when", "where", "which", "while", "who", "whom", "why", "will", "with", "you", "your",
}
