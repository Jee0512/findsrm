"""Reranking utilities for FindSRM.

Includes:
- Offline heuristic reranker (query-term coverage + bigram overlap)
- Lazy-loaded CrossEncoder reranker (cross-encoder/ms-marco-MiniLM-L-6-v2)
"""
from .text import terms

_CE_CACHE = {}


def rerank_score(query, text):
    """Score (query, text) by 70% unique query-term coverage + 30% bigram overlap."""
    q, t = terms(query), terms(text)
    if not q:
        return 0.0
    tset = set(t)
    cov = sum(1 for x in set(q) if x in tset) / len(set(q))
    qb = set(zip(q, q[1:]))
    tb = set(zip(t, t[1:]))
    big = len(qb & tb) / len(qb) if qb else 0.0
    return 0.7 * cov + 0.3 * big


def rerank_chunks(query, candidate_indices, chunks):
    """Return candidate indices sorted from highest to lowest heuristic rerank_score."""
    return sorted(candidate_indices, key=lambda i: -rerank_score(query, chunks[i].text))


def _get_cross_encoder(model_name):
    if model_name not in _CE_CACHE:
        from sentence_transformers import CrossEncoder

        try:
            _CE_CACHE[model_name] = CrossEncoder(model_name, local_files_only=True)
        except Exception:
            _CE_CACHE[model_name] = CrossEncoder(model_name)
    return _CE_CACHE[model_name]


def cross_encoder_rerank(query, candidate_indices, chunks, model_name="cross-encoder/ms-marco-MiniLM-L-6-v2"):
    """Rerank candidate indices using a lazy-loaded MS-MARCO CrossEncoder."""
    if not candidate_indices:
        return []
    ce = _get_cross_encoder(model_name)
    pairs = [(query, chunks[i].text) for i in candidate_indices]
    scores = ce.predict(pairs)
    scored = sorted(zip(candidate_indices, scores), key=lambda x: -float(x[1]))
    return [idx for idx, _ in scored]
