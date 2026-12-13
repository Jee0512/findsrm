"""Retrievers for FindSRM.

Includes:
- BM25 implemented from scratch (offline, zero dependencies)
- Dense LSA via TF-IDF + TruncatedSVD (offline, zero downloads)
- MiniLMDense via sentence-transformers (lazy-loaded, disk-cached in data/cache)
- Reciprocal Rank Fusion (RRF) and query coverage helpers
"""
from collections import Counter
import hashlib
import json
import math
import os

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from .rerank import rerank_score
from .text import terms

_ST_MODEL_CACHE = {}


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(terms(c.text)) for c in chunks]
        self.len = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.len) / len(self.len) if self.len else 1.0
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
    """Offline 'vector' search: TF-IDF followed by SVD (LSA) gives dense embeddings with no downloads."""

    def __init__(self, chunks, dims=64, seed=0):
        self.vec = TfidfVectorizer(analyzer=lambda s: terms(s) + [a + "_" + b for a, b in zip(terms(s), terms(s)[1:])])
        X = self.vec.fit_transform([c.text for c in chunks])
        k = max(2, min(dims, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(k, random_state=seed).fit(X)
        self.M = self._norm(self.svd.transform(X))

    @staticmethod
    def _norm(M):
        return M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)

    def scores(self, query):
        q = self._norm(self.svd.transform(self.vec.transform([query])))
        return (self.M @ q.T).ravel()


def _get_sentence_transformer(model_name):
    if model_name not in _ST_MODEL_CACHE:
        from sentence_transformers import SentenceTransformer

        try:
            _ST_MODEL_CACHE[model_name] = SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            _ST_MODEL_CACHE[model_name] = SentenceTransformer(model_name)
    return _ST_MODEL_CACHE[model_name]


class MiniLMDense:
    """Neural dense retriever (all-MiniLM-L6-v2), lazy-loaded and cached on disk."""

    def __init__(self, chunks, model_name="all-MiniLM-L6-v2", cache_dir="data/cache"):
        self.model_name = model_name
        self.cache_dir = cache_dir
        self.model = _get_sentence_transformer(model_name)
        self.cache_path = self._cache_key_path(chunks)
        self.used_cache = False

        if self.cache_dir and os.path.isfile(self.cache_path):
            self.M = np.load(self.cache_path)
            if self.M.shape[0] == len(chunks):
                self.used_cache = True
                return

        texts = [c.text for c in chunks]
        if texts:
            self.M = np.asarray(self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False))
        else:
            self.M = np.zeros((0, 384), dtype=np.float32)

        if self.cache_dir:
            os.makedirs(self.cache_dir, exist_ok=True)
            np.save(self.cache_path, self.M)

    def _cache_key_path(self, chunks):
        payload = json.dumps(
            {"model": self.model_name, "chunks": [(c.id, c.text) for c in chunks]},
            sort_keys=True,
        ).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()[:16]
        safe_name = self.model_name.replace("/", "_")
        return os.path.join(self.cache_dir or ".", f"{safe_name}_{digest}.npy")

    def scores(self, query):
        if not len(self.M):
            return np.zeros(0)
        q = np.asarray(self.model.encode([query], normalize_embeddings=True, show_progress_bar=False))
        return (self.M @ q.T).ravel()


def minmax_norm(scores):
    """Scale a score sequence linearly into [0.0, 1.0] without dividing by zero."""
    arr = np.asarray(scores, dtype=float)
    if len(arr) == 0:
        return arr
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo <= 1e-12:
        return np.zeros_like(arr, dtype=float)
    return (arr - lo) / (hi - lo)


def rrf(rankings, k=60):
    """Reciprocal Rank Fusion: merges several ranked lists into one."""
    fused = Counter()
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            fused[idx] += 1.0 / (k + rank + 1)
    return fused


def coverage(query, text):
    q = set(terms(query))
    return len(q & set(terms(text))) / len(q) if q else 0.0
