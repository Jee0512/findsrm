"""Reranking utilities for FindSRM.

Offline heuristic reranker scores candidate chunks using query-term coverage
and bigram overlap. Later stages add cross-encoder reranking as an option.
"""
from .text import terms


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
    """Return candidate indices sorted from highest to lowest rerank_score."""
    return sorted(candidate_indices, key=lambda i: -rerank_score(query, chunks[i].text))
