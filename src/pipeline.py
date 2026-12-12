"""End-to-end RAG pipeline for FindSRM.

Combines document loading, BM25 + Dense + RRF retrieval, heuristic reranking,
coverage/score-based abstention, and offline extractive (or optional LLM) generation.
"""
import os
import re
import time
import uuid

from .generate import extractive_answer, strict_llm_answer
from .ingest import build_chunks
from .llm import LLMClient
from .rerank import cross_encoder_rerank, rerank_chunks, rerank_score
from .retrieval import BM25, Dense, MiniLMDense, coverage, rrf

DEFAULT = dict(
    chunking="paragraph",
    retriever="hybrid",
    rerank=True,
    top_k=3,
    min_coverage=0.5,
    min_score=0.2,
    seed=0,
    query_rewrite=False,
    cache_dir="data/cache",
)

QUERY_SYNONYMS = {
    "exam": "examination",
    "exams": "examinations",
    "cgpa": "cumulative grade point average",
    "sgpa": "semester grade point average",
    "coe": "controller of examinations",
    "mca": "master of computer applications",
    "arrear": "supplementary",
    "re-evaluation": "revaluation",
}


def rewrite_query(query):
    """Expand common SRMIST academic abbreviations/synonyms for retrieval."""
    tokens = re.findall(r"[A-Za-z0-9-]+", query.lower())
    extras = [QUERY_SYNONYMS[t] for t in tokens if t in QUERY_SYNONYMS and QUERY_SYNONYMS[t] not in query.lower()]
    return f"{query} {' '.join(extras)}".strip() if extras else query


class RAG:
    def __init__(self, docs_dir="data/docs", include_samples=False, sample_dir="data/sample_docs", llm_client=None, **cfg):
        self.docs_dir = docs_dir
        self.include_samples = include_samples
        self.sample_dir = sample_dir
        self.llm_client = llm_client
        self.cfg = {**DEFAULT, **cfg}
        self.reload(docs_dir)

    def reload(self, docs_dir=None):
        """Rebuild chunks and retrieval indices from disk."""
        if docs_dir is not None:
            self.docs_dir = docs_dir
        chunk_kw = {}
        for key in ("size", "overlap", "window", "max_words"):
            if key in self.cfg and self.cfg[key] is not None:
                chunk_kw[key] = self.cfg[key]
        self.chunks = build_chunks(
            self.docs_dir,
            self.cfg["chunking"],
            include_samples=self.include_samples,
            sample_folder=self.sample_dir,
            **chunk_kw,
        )
        self.bm25 = BM25(self.chunks) if self.chunks else None
        self.dense = Dense(self.chunks, seed=self.cfg.get("seed", 0)) if self.chunks else None
        self.minilm = (
            MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            if self.chunks and self.cfg["retriever"] in ("minilm", "hybrid_minilm")
            else None
        )

    def topics(self):
        """Return ordered unique topics present in indexed chunks."""
        preferred = ["Academics", "Exams", "Fees", "Hostel", "Placements"]
        found = {c.topic for c in self.chunks if c.topic}
        ordered = [t for t in preferred if t in found]
        extras = sorted(found - set(ordered))
        return ["All"] + ordered + extras

    # ---------- retrieval ----------
    def retrieve(self, query, k=None, topic=None, return_pool=False):
        if not self.chunks:
            return ([], []) if return_pool else []
        k = k or self.cfg["top_k"]
        mode = self.cfg["retriever"]
        pool = 10
        eff_query = rewrite_query(query) if self.cfg.get("query_rewrite") else query

        if topic and topic.strip().lower() != "all":
            want = topic.strip().lower()
            allowed = [i for i, c in enumerate(self.chunks) if c.topic.lower() == want]
            if not allowed:
                return ([], []) if return_pool else []
        else:
            allowed = list(range(len(self.chunks)))

        b = self.bm25.scores(eff_query)
        d = self.dense.scores(eff_query)
        rank = lambda s: sorted(allowed, key=lambda i: -s[i])[:pool]
        if mode == "bm25":
            ids = rank(b)
        elif mode == "dense":
            ids = rank(d)
        elif mode == "minilm":
            if self.minilm is None:
                self.minilm = MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            ids = rank(self.minilm.scores(eff_query))
        elif mode == "hybrid_minilm":
            if self.minilm is None:
                self.minilm = MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            m = self.minilm.scores(eff_query)
            ids = [i for i, _ in rrf([rank(b), rank(m)]).most_common(pool)]
        else:
            ids = [i for i, _ in rrf([rank(b), rank(d)]).most_common(pool)]

        rerank_mode = self.cfg["rerank"]
        if rerank_mode == "cross_encoder":
            ids = cross_encoder_rerank(eff_query, ids, self.chunks)
        elif rerank_mode:
            ids = rerank_chunks(eff_query, ids, self.chunks)
        top_k_chunks = [self.chunks[i] for i in ids[:k]]
        if return_pool:
            return top_k_chunks, [self.chunks[i] for i in ids]
        return top_k_chunks

    # ---------- generation helpers ----------
    def _extractive(self, query, ctx):
        return extractive_answer(query, ctx, chunking=self.cfg["chunking"])

    def _llm(self, query, ctx):
        return strict_llm_answer(query, ctx, client=self.llm_client)

    @staticmethod
    def _chunk_sources(ctx):
        """Return per-chunk provenance dicts, excluding fictional sample fixtures."""
        return [
            {
                "title": c.title or c.doc,
                "url": c.url,
                "updated": c.updated,
                "chunk_id": c.id,
                "page": getattr(c, "page", 1),
                "doc": c.doc,
                "topic": c.topic,
            }
            for c in ctx
            if getattr(c, "source_type", "official") != "sample"
        ]

    @staticmethod
    def _unique_source_docs(ctx):
        seen = set()
        docs = []
        for c in ctx:
            if getattr(c, "source_type", "official") == "sample":
                continue
            key = (c.doc, c.title, c.url)
            if key in seen:
                continue
            seen.add(key)
            docs.append(
                {
                    "id": c.id,
                    "doc": c.doc,
                    "title": c.title or c.doc,
                    "url": c.url,
                    "topic": c.topic,
                    "updated": c.updated,
                    "page": getattr(c, "page", 1),
                }
            )
        return docs

    def ask(self, query, topic=None):
        """Retrieve relevant chunks, apply abstention gate, and generate an answer."""
        t0 = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        ctx = self.retrieve(query, topic=topic)
        top_cov = max((coverage(query, c.text) for c in ctx), default=0.0)
        top_rerank = max((rerank_score(query, c.text) for c in ctx), default=0.0)

        if not ctx or top_cov < self.cfg["min_coverage"] or top_rerank < self.cfg.get("min_score", 0.0):
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return dict(
                answer="I don't know. The public documents do not cover this.",
                abstained=True,
                sources=[],
                source_docs=[],
                context=ctx,
                latency=latency_ms,
                request_id=request_id,
                tokens=0,
                cost_usd=0.0,
            )

        client = self.llm_client or LLMClient()
        use_llm = client.is_enabled() and not os.getenv("RAG_OFFLINE")
        if use_llm:
            llm_out = strict_llm_answer(query, ctx, client=client)
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            if llm_out["abstained"]:
                return dict(
                    answer=llm_out["answer"],
                    abstained=True,
                    sources=[],
                    source_docs=[],
                    context=ctx,
                    latency=latency_ms,
                    request_id=request_id,
                    tokens=llm_out["tokens"],
                    cost_usd=llm_out["cost_usd"],
                )
            return dict(
                answer=llm_out["answer"],
                abstained=False,
                sources=self._chunk_sources(ctx),
                source_docs=self._unique_source_docs(ctx),
                context=ctx,
                latency=latency_ms,
                request_id=request_id,
                tokens=llm_out["tokens"],
                cost_usd=llm_out["cost_usd"],
            )

        answer = self._extractive(query, ctx)
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return dict(
            answer=answer,
            abstained=False,
            sources=self._chunk_sources(ctx),
            source_docs=self._unique_source_docs(ctx),
            context=ctx,
            latency=latency_ms,
            request_id=request_id,
            tokens=0,
            cost_usd=0.0,
        )
