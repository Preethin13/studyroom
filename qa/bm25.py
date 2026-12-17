"""Okapi BM25 over short lecture passages."""

import math
import re

STOP = {
    "a", "an", "the", "of", "to", "and", "is", "in", "on", "for", "that", "this",
    "it", "we", "you", "as", "be", "or", "if", "are", "was", "with", "by", "from",
    "at", "do", "does", "so", "just", "now", "ok", "okay", "its", "into", "than",
    "then", "there", "their",     "what", "when", "how", "which", "who", "whom", "about", "lecture", "today", "class",
}

_REPLACEMENTS = (
    ("ε", " epsilon "),
    ("∪", " union "),
    ("∘", " concatenation "),
    ("∗", " star "),
    ("2^n", " twotothen "),
    ("n^2", " nsquared "),
    ("n + 1", " nplusone "),
    ("n+1", " nplusone "),
)


def tokenize(text):
    lowered = (text or "").lower()
    for src, dst in _REPLACEMENTS:
        lowered = lowered.replace(src, dst)
    return [tok for tok in re.findall(r"[a-z0-9]+", lowered) if tok not in STOP and len(tok) > 1]


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.n = len(docs)
        self.avg = (sum(len(doc) for doc in docs) / self.n) if docs else 0.0
        df = {}
        for doc in docs:
            for term in set(doc):
                df[term] = df.get(term, 0) + 1
        self.idf = {
            term: math.log(1 + (self.n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score(self, query_tokens, index):
        doc = self.docs[index]
        if not doc or not query_tokens:
            return 0.0
        counts = {}
        for term in doc:
            counts[term] = counts.get(term, 0) + 1
        length = len(doc)
        total = 0.0
        for term in query_tokens:
            freq = counts.get(term)
            if not freq:
                continue
            idf = self.idf.get(term, 0.0)
            denom = freq + self.k1 * (1 - self.b + self.b * length / self.avg)
            total += idf * (freq * (self.k1 + 1)) / denom
        return total

    def rank(self, query, limit=10):
        tokens = tokenize(query)
        scored = [(self.score(tokens, i), i) for i in range(self.n)]
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [(index, score) for score, index in scored[:limit] if score > 0]
