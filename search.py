"""Step 3: every way of searching the index.

Modes: auto, bm25, tfidf, boolean, wildcard, phrase.
`auto` looks at the query and picks the right one for you.
"""
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from config import BM25_B, BM25_K1
from indexer import Index
from preprocess import preprocess, stem

MODES = ["auto", "bm25", "tfidf", "boolean", "wildcard", "phrase"]


@dataclass
class Result:
    mode: str
    hits: list = field(default_factory=list)      # [(doc, score)]
    highlight: set = field(default_factory=set)   # stems to highlight
    note: str = ""
    total: int = 0


def detect_mode(query: str) -> str:
    q = query.strip()
    if len(q) > 2 and q[0] == '"' and q[-1] == '"' and q.count('"') == 2:
        return "phrase"
    if re.search(r"\b(AND|OR|NOT)\b", q) or "(" in q:
        return "boolean"
    if "*" in q:
        return "wildcard"
    return "bm25"


class SearchEngine:
    def __init__(self, index: Index):
        self.ix = index

    # ---------- public ----------
    def search(self, query: str, mode: str = "auto", top_n: int = 10) -> Result:
        query = query.strip()
        if not query:
            return Result("empty")
        used = detect_mode(query) if mode == "auto" else mode
        stems: set = set()
        note = ""

        if used == "phrase":
            stems = set(preprocess(query.strip('"')))
            scores = self._phrase(query)
        elif used == "boolean":
            docs, stems = self._boolean(query)
            scores = self._rank(docs, stems)
        elif used == "wildcard":
            docs, stems, note = self._wildcard(query)
            scores = self._rank(docs, stems)
        elif used == "tfidf":
            stems = set(preprocess(query))
            scores = self._tfidf(preprocess(query))
        else:
            used = "bm25"
            stems = set(preprocess(query))
            scores = self._bm25(preprocess(query))

        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return Result(used, ranked[:top_n], stems, note, total=len(ranked))

    def expand_wildcard(self, pattern: str) -> list[str]:
        rx = re.compile(re.escape(pattern.lower()).replace(r"\*", "[a-z]*") + r"\Z")
        return sorted(w for w in self.ix.word_docs if rx.match(w))

    # ---------- rankers ----------
    def _bm25(self, stems: list[str]) -> dict[str, float]:
        ix, scores = self.ix, defaultdict(float)
        for s in set(stems):
            idf = ix.bm25_idf(s)
            for doc, pos in ix.postings.get(s, {}).items():
                tf, dl = len(pos), ix.doc_len[doc]
                scores[doc] += idf * tf * (BM25_K1 + 1) / (tf + BM25_K1 * (1 - BM25_B + BM25_B * dl / ix.avg_len))
        return dict(scores)

    def _tfidf(self, stems: list[str]) -> dict[str, float]:
        ix = self.ix
        qw = {s: c * ix.tfidf_idf(s) for s, c in Counter(stems).items() if s in ix.postings}
        qn = math.sqrt(sum(w * w for w in qw.values()))
        if not qn:
            return {}
        dot = defaultdict(float)
        for s, w in qw.items():
            idf = ix.tfidf_idf(s)
            for doc, pos in ix.postings[s].items():
                dot[doc] += w * len(pos) * idf
        return {d: v / (qn * ix.norms[d]) for d, v in dot.items() if ix.norms.get(d)}

    def _rank(self, docs: set, stems: set) -> dict[str, float]:
        """Order a matched set (Boolean / wildcard) by BM25 so results aren't arbitrary."""
        bm = self._bm25(list(stems))
        return {d: bm.get(d, 0.0) for d in docs}

    # ---------- phrase ----------
    def _phrase(self, query: str) -> dict[str, float]:
        stems = preprocess(query.strip('"'))
        if not stems:
            return {}
        plist = [self.ix.postings.get(s, {}) for s in stems]
        docs = set(plist[0])
        for p in plist[1:]:
            docs &= set(p)
        scores = {}
        for d in docs:
            sets = [set(p[d]) for p in plist]
            n = sum(1 for p0 in plist[0][d] if all((p0 + i) in sets[i] for i in range(1, len(stems))))
            if n:
                scores[d] = float(n)
        return scores

    # ---------- term lookup ----------
    def _term_docs(self, token: str):
        """Docs containing one query term (stemmed, or wildcard-expanded)."""
        if "*" in token:
            docs, stems = set(), set()
            for w in self.expand_wildcard(token):
                docs |= self.ix.word_docs[w]
                stems.add(stem(w))
            return docs, stems
        stems = preprocess(token)
        if not stems:
            return None                      # stopword: ignore
        docs = set(self.ix.postings.get(stems[0], {}))
        for s in stems[1:]:
            docs &= set(self.ix.postings.get(s, {}))
        return docs, set(stems)

    def _wildcard(self, query: str):
        docs, stems, notes = None, set(), []
        for tok in query.split():
            r = self._term_docs(tok)
            if r is None:
                continue
            d, st = r
            docs = d if docs is None else docs & d
            stems |= st
            if "*" in tok:
                found = self.expand_wildcard(tok)
                notes.append(f"{tok} matched {', '.join(found[:8])}" + (" …" if len(found) > 8 else "")
                             if found else f"{tok} matched no words")
        return docs or set(), stems, "; ".join(notes)

    # ---------- boolean (AND / OR / NOT with parentheses) ----------
    def _boolean(self, query: str):
        tokens, stems, prev_operand = [], set(), False
        for t in re.findall(r"\(|\)|[^\s()]+", query):
            u = t.upper()
            if u in ("AND", "OR"):
                tokens.append(u); prev_operand = False
            elif u == "NOT":
                if prev_operand: tokens.append("AND")
                tokens.append("NOT"); prev_operand = False
            elif t == "(":
                if prev_operand: tokens.append("AND")
                tokens.append("("); prev_operand = False
            elif t == ")":
                tokens.append(")"); prev_operand = True
            else:
                r = self._term_docs(t)
                if r is None:
                    continue
                docs, st = r
                stems |= st
                if prev_operand: tokens.append("AND")
                tokens.append(frozenset(docs)); prev_operand = True

        # shunting-yard: NOT > AND > OR
        prec = {"OR": 1, "AND": 2, "NOT": 3}
        out, ops = [], []
        for tok in tokens:
            if isinstance(tok, frozenset):
                out.append(tok)
            elif tok == "(":
                ops.append(tok)
            elif tok == ")":
                while ops and ops[-1] != "(":
                    out.append(ops.pop())
                if ops:
                    ops.pop()
            elif tok == "NOT":
                ops.append(tok)
            else:
                while ops and ops[-1] != "(" and prec[ops[-1]] >= prec[tok]:
                    out.append(ops.pop())
                ops.append(tok)
        out += [o for o in reversed(ops) if o != "("]

        everything, stack = frozenset(self.ix.docs), []
        try:
            for tok in out:
                if isinstance(tok, frozenset):
                    stack.append(tok)
                elif tok == "NOT":
                    stack.append(everything - stack.pop())
                else:
                    b, a = stack.pop(), stack.pop()
                    stack.append(a & b if tok == "AND" else a | b)
            return set(stack[-1]) if stack else set(), stems
        except IndexError:
            return set(), stems
