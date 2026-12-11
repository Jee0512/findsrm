import os

import numpy as np

from .ingest import build_chunks
from .retrieval import BM25, Dense, coverage, rerank_score, rrf
from .text import sentences, terms

DEFAULT = dict(chunking="paragraph", retriever="hybrid", rerank=True, top_k=3, min_coverage=0.5)


class RAG:
    def __init__(self, docs_dir="data/docs", include_samples=False, sample_dir="data/sample_docs", **cfg):
        self.docs_dir = docs_dir
        self.include_samples = include_samples
        self.sample_dir = sample_dir
        self.cfg = {**DEFAULT, **cfg}
        self.reload(docs_dir)

    def reload(self, docs_dir=None):
        """Rebuild chunks and retrieval indices from disk."""
        if docs_dir is not None:
            self.docs_dir = docs_dir
        self.chunks = build_chunks(
            self.docs_dir,
            self.cfg["chunking"],
            include_samples=self.include_samples,
            sample_folder=self.sample_dir,
        )
        self.bm25 = BM25(self.chunks) if self.chunks else None
        self.dense = Dense(self.chunks) if self.chunks else None

    def topics(self):
        """Return ordered unique topics present in indexed chunks."""
        preferred = ["Academics", "Exams", "Fees", "Hostel", "Placements"]
        found = {c.topic for c in self.chunks if c.topic}
        ordered = [t for t in preferred if t in found]
        extras = sorted(found - set(ordered))
        return ["All"] + ordered + extras

    # ---------- retrieval ----------
    def retrieve(self, query, k=None, topic=None):
        if not self.chunks:
            return []
        k = k or self.cfg["top_k"]
        mode = self.cfg["retriever"]
        pool = 10

        if topic and topic.strip().lower() != "all":
            want = topic.strip().lower()
            allowed = [i for i, c in enumerate(self.chunks) if c.topic.lower() == want]
            if not allowed:
                return []
        else:
            allowed = list(range(len(self.chunks)))

        b = self.bm25.scores(query)
        d = self.dense.scores(query)
        rank = lambda s: sorted(allowed, key=lambda i: -s[i])[:pool]
        if mode == "bm25":
            ids = rank(b)
        elif mode == "dense":
            ids = rank(d)
        else:
            ids = [i for i, _ in rrf([rank(b), rank(d)]).most_common(pool)]
        if self.cfg["rerank"]:
            ids = sorted(ids, key=lambda i: -rerank_score(query, self.chunks[i].text))
        return [self.chunks[i] for i in ids[:k]]

    # ---------- generation ----------
    def _extractive(self, query, ctx):
        """Pick the most relevant sentences from retrieved chunks using greedy query coverage."""
        cands = []
        seen = set()
        for c in ctx:
            body = c.text.split(": ", 1)[-1] if self.cfg["chunking"] == "paragraph" else c.text
            for s in sentences(body):
                if s not in seen:
                    seen.add(s)
                    cands.append((rerank_score(query, s), s))
        if not cands:
            return ""
        cands.sort(key=lambda x: -x[0])

        q_terms = set(terms(query))
        picked = []
        uncovered = set(q_terms)
        remaining = list(cands)

        for _ in range(3):
            if not remaining:
                break
            if not picked:
                best_idx = 0
            else:
                # Prefer sentences that cover remaining uncovered query terms
                best_idx = max(
                    range(len(remaining)),
                    key=lambda idx: (
                        len(uncovered & set(terms(remaining[idx][1]))),
                        remaining[idx][0],
                    ),
                )
                gain = len(uncovered & set(terms(remaining[best_idx][1])))
                if len(picked) >= 2 and gain == 0:
                    break
            _, sent = remaining.pop(best_idx)
            picked.append(sent)
            uncovered -= set(terms(sent))
            if len(picked) >= 2 and not uncovered:
                break

        return " ".join(picked)

    def _llm(self, query, ctx):
        """Optional: set ANTHROPIC_API_KEY (pip install anthropic) to use a real LLM."""
        import anthropic

        context = "\n\n".join(f"[{i + 1}] ({c.title or c.doc}) {c.text}" for i, c in enumerate(ctx))
        msg = anthropic.Anthropic().messages.create(
            model=os.getenv("RAG_MODEL", "claude-haiku-4-5"),
            max_tokens=300,
            system="Answer ONLY from the context about SRMIST public documents. Cite sources like [1]. If the answer is not in the context, say exactly: I don't know.",
            messages=[{"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}],
        )
        return msg.content[0].text

    @staticmethod
    def _unique_source_docs(ctx):
        seen = set()
        docs = []
        for c in ctx:
            # Never surface fictional sample fixtures to users as official sources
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
        ctx = self.retrieve(query, topic=topic)
        top_cov = max((coverage(query, c.text) for c in ctx), default=0.0)
        if not ctx or top_cov < self.cfg["min_coverage"]:
            return dict(
                answer="I don't know. The public documents do not cover this.",
                abstained=True,
                sources=[],
                source_docs=[],
                context=ctx,
            )
        use_llm = bool(os.getenv("ANTHROPIC_API_KEY") and not os.getenv("RAG_OFFLINE"))
        answer = self._llm(query, ctx) if use_llm else self._extractive(query, ctx)
        return dict(
            answer=answer,
            abstained=False,
            sources=[c.id for c in ctx],
            source_docs=self._unique_source_docs(ctx),
            context=ctx,
        )
