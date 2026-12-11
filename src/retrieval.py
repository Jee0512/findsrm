"""Retrievers written from scratch so you can explain every line in the viva."""
import math
from collections import Counter

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from .text import terms


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(terms(c.text)) for c in chunks]
        self.len = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query):
        q = terms(query)
        out = np.zeros(len(self.docs))
        for i, d in enumerate(self.docs):
            for t in q:
                if t in d:
                    f = d[t]
                    out[i] += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


class Dense:
    """Offline 'vector' search: TF-IDF followed by SVD (LSA) gives dense embeddings with no downloads.
    Swap in sentence-transformers later by replacing encode() (see README)."""

    def __init__(self, chunks, dims=64):
        self.vec = TfidfVectorizer(analyzer=lambda s: terms(s) + [a + "_" + b for a, b in zip(terms(s), terms(s)[1:])])
        X = self.vec.fit_transform([c.text for c in chunks])
        k = max(2, min(dims, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(k, random_state=0).fit(X)
        self.M = self._norm(self.svd.transform(X))

    @staticmethod
    def _norm(M):
        return M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)

    def scores(self, query):
        q = self._norm(self.svd.transform(self.vec.transform([query])))
        return (self.M @ q.T).ravel()


def rrf(rankings, k=60):
    """Reciprocal Rank Fusion: merges several ranked lists into one."""
    fused = Counter()
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            fused[idx] += 1.0 / (k + rank + 1)
    return fused


def rerank_score(query, text):
    """Cheap reranker: query term coverage + bigram match. Replace with a cross-encoder later."""
    q, t = terms(query), terms(text)
    if not q:
        return 0.0
    tset = set(t)
    cov = sum(1 for x in set(q) if x in tset) / len(set(q))
    qb = set(zip(q, q[1:]))
    tb = set(zip(t, t[1:]))
    big = len(qb & tb) / len(qb) if qb else 0.0
    return 0.7 * cov + 0.3 * big


def coverage(query, text):
    q = set(terms(query))
    return len(q & set(terms(text))) / len(q) if q else 0.0
