"""Step 2: build (and save/load) the search index.

The index keeps a *positional* inverted index (term -> doc -> positions), which
powers Boolean, phrase, wildcard, BM25 and TF-IDF search from a single structure.
"""
import math
import pickle
from collections import Counter, defaultdict
from pathlib import Path

from config import INDEX_PATH, TEXT_DIR
from preprocess import is_keeper, stem, words


def read_texts(folder: Path = TEXT_DIR) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8", errors="ignore")
            for p in sorted(folder.glob("*.txt"))}


def guess_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line[:90]
    return fallback


class Index:
    def __init__(self):
        self.docs: dict[str, str] = {}
        self.titles: dict[str, str] = {}
        self.postings: dict[str, dict[str, list[int]]] = {}
        self.word_docs: dict[str, set[str]] = {}   # raw word -> docs (for wildcards)
        self.surface: dict[str, str] = {}          # stem -> readable word
        self.doc_len: dict[str, int] = {}
        self.norms: dict[str, float] = {}
        self.keywords: dict[str, list[str]] = {}
        self.N = 0
        self.avg_len = 1.0

    # ---------- build ----------
    def build(self, docs: dict[str, str]) -> "Index":
        self.docs = dict(docs)
        postings: dict = defaultdict(dict)
        word_docs: dict = defaultdict(set)
        surface: dict = defaultdict(Counter)

        for name, text in self.docs.items():
            self.titles[name] = guess_title(text, name)
            tokens = []
            for w in words(text):
                if is_keeper(w):
                    s = stem(w)
                    tokens.append(s)
                    surface[s][w] += 1
                    word_docs[w].add(name)
            self.doc_len[name] = len(tokens)
            for pos, s in enumerate(tokens):
                postings[s].setdefault(name, []).append(pos)

        self.postings = dict(postings)
        self.word_docs = dict(word_docs)
        self.surface = {s: c.most_common(1)[0][0] for s, c in surface.items()}
        self.N = len(self.docs)
        self.avg_len = max(sum(self.doc_len.values()) / max(self.N, 1), 1.0)
        self._precompute()
        return self

    def _precompute(self):
        norms: dict = defaultdict(float)
        top: dict = defaultdict(list)
        for term, plist in self.postings.items():
            idf = self.tfidf_idf(term)
            for doc, pos in plist.items():
                w = len(pos) * idf
                norms[doc] += w * w
                top[doc].append((w, term))
        self.norms = {d: math.sqrt(v) for d, v in norms.items()}
        self.keywords = {d: [self.surface[t] for _, t in sorted(v, reverse=True)[:6]]
                         for d, v in top.items()}

    # ---------- weights ----------
    def df(self, term: str) -> int:
        return len(self.postings.get(term, ()))

    def tfidf_idf(self, term: str) -> float:
        return math.log((1 + self.N) / (1 + self.df(term))) + 1

    def bm25_idf(self, term: str) -> float:
        df = self.df(term)
        return math.log(1 + (self.N - df + 0.5) / (df + 0.5))

    # ---------- save / load ----------
    def save(self, path: Path = INDEX_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self.__dict__, f)

    @classmethod
    def load(cls, path: Path = INDEX_PATH) -> "Index":
        ix = cls()
        with open(path, "rb") as f:
            ix.__dict__.update(pickle.load(f))
        return ix


def load_or_build() -> Index:
    if INDEX_PATH.exists():
        return Index.load()
    ix = Index().build(read_texts())
    if ix.N:
        ix.save()
    return ix
