"""End-to-end RAG pipeline for FindSRM.

Combines document loading, BM25 + Dense + RRF retrieval, heuristic reranking,
coverage/score-based abstention, and offline extractive (or optional LLM) generation.
"""
import os
import re
import time
import uuid

from .calendar_parser import extract_calendar_for_query
from .conflict import assess_freshness, build_conflict_answer, detect_conflicts
from .generate import cited_extractive_answer, extractive_answer, strict_llm_answer
from .ingest import build_chunks
from .llm import LLMClient
from .normalize import CorpusNormalizer
from .rerank import cross_encoder_rerank, rerank_chunks, rerank_score
from .retrieval import BM25, Dense, MiniLMDense, coverage, minmax_norm, rrf
from .stats import calibrate_confidence

DEFAULT = dict(
    chunking="paragraph",
    retriever="hybrid",
    rerank=True,
    top_k=3,
    pool_size=10,
    min_coverage=0.5,
    min_score=0.2,
    seed=0,
    query_rewrite=False,
    query_prefix="",
    fusion_alpha=0.5,
    include_prefix=True,
    typo_normalize=True,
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


def normalize_batch(batch):
    """Normalize user batch selection (e.g. '2020 admissions' -> '2020', 'All'/empty -> None)."""
    if not batch:
        return None
    raw = str(batch).strip()
    if not raw or raw.lower() in ("all", "any", "none", "not selected"):
        return None
    m = re.search(r"\b(20\d{2})\b", raw)
    return m.group(1) if m else raw


def query_mentions_batch(query):
    """Extract an explicit regulation/calendar year if mentioned directly in the query."""
    m = re.search(r"\b(20\d{2})\b", query or "")
    return m.group(1) if m else None


FOLLOWUP_HINT_RE = re.compile(
    r"^(?:and|what about|how about|for|in|also|what if)\b|\b(?:it|that|this|those|them|same)\b",
    re.IGNORECASE,
)


def resolve_followup_query(question, history=None):
    """Expand elliptical follow-up questions with key context from prior conversation turn."""
    q = (question or "").strip()
    if not q or not history:
        return q
    last = history[-1] if isinstance(history[-1], dict) else {}
    prev_q = (last.get("question") or "").strip()
    if not prev_q or prev_q.lower() == q.lower():
        return q
    words = q.split()
    if len(words) <= 6 or FOLLOWUP_HINT_RE.search(q):
        q_low = q.lower()
        extras = [
            w
            for w in re.findall(r"[A-Za-z0-9-]+", prev_q)
            if len(w) >= 4 and w.lower() not in q_low and w.lower() not in {"what", "when", "which", "where", "does", "about", "many", "from", "with", "that", "this", "according", "srmist"}
        ]
        if extras:
            return f"{q} ({' '.join(extras[:6])})"
    return q


def build_no_answer_help(query, rag=None):
    """Provide helpful nearest topics, suggested indexed questions, and office routing on abstention."""
    q_low = (query or "").lower()
    if any(w in q_low for w in ("hostel", "curfew", "mess", "room", "warden", "boarding")):
        office = "Student Affairs / Hostel Administration Office (check official contacts at https://www.srmist.edu.in)"
    elif any(w in q_low for w in ("fee", "tuition", "scholarship", "loan", "bank", "refund", "fine")):
        office = "Admissions / Finance & Accounts Office (check official portal at https://www.srmist.edu.in)"
    elif any(w in q_low for w in ("placement", "package", "recruit", "company", "career", "job")):
        office = "Career Centre / Placement Cell (check https://www.srmist.edu.in/career-centre/)"
    elif any(w in q_low for w in ("exam", "hall ticket", "revaluation", "retotal", "grade", "marks", "arrears", "supplementary")):
        office = "Office of the Controller of Examinations (CoE) — verify via https://www.srmist.edu.in"
    else:
        office = "Faculty Dean / Department Academic Office (or Student Helpdesk at https://www.srmist.edu.in)"

    topics = [t for t in (rag.topics() if rag else ["All", "Academics", "Exams"]) if t != "All"]
    suggestions = [
        ("Academics", "What is the minimum attendance required to write the end semester exam?"),
        ("Exams", "Within how many days can students apply for Review, Revaluation, and Retotaling?"),
        ("Academics", "When do Semester 1 classes and University Theory Exams commence in FSH Academic Calendar 2025-2026?"),
        ("Exams", "What should a student do if they lost their examination hall ticket?"),
    ]
    if "exam" in q_low or "mark" in q_low or "grade" in q_low:
        nearest = [t for t in ("Exams", "Academics") if t in topics] or topics
        ranked_sugg = sorted(suggestions, key=lambda x: 0 if x[0] == "Exams" else 1)
    else:
        nearest = [t for t in ("Academics", "Exams") if t in topics] or topics
        ranked_sugg = suggestions

    return {
        "nearest_topics": nearest,
        "suggested_questions": [q for _, q in ranked_sugg[:3]],
        "contact_office": office,
    }


def build_followup_suggestions(query, ctx):
    """Suggest 2-3 natural follow-up questions based on retrieved topic/document."""
    docs_text = " ".join((c.doc + " " + c.topic) for c in (ctx or [])).lower()
    q_low = (query or "").lower()
    pool = []
    if "calendar" in docs_text or "semester" in q_low:
        pool = [
            "What is the Last Working Day for Semester 4?",
            "When do Semester 3 classes commence for II Year PG?",
            "What are the Internal Assessment dates in Semester 1?",
        ]
    elif "examination" in docs_text or "exam" in q_low or "hall ticket" in q_low:
        pool = [
            "What is the maximum condonation percentage allowed?",
            "Within how many days can students apply for revaluation?",
            "What is the punishment for malpractice in examinations?",
        ]
    else:
        pool = [
            "What is the summer internship duration requirement for MCA?",
            "How are CLA-1 through CLA-4 internal assessments weighted?",
            "What happens if a candidate is found ineligible before the exam?",
        ]
    return [s for s in pool if s.lower() != q_low][:3]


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
        for key in ("size", "overlap", "window", "max_words", "include_prefix"):
            if key in self.cfg and self.cfg[key] is not None:
                chunk_kw[key] = self.cfg[key]
        self.chunks = build_chunks(
            self.docs_dir,
            self.cfg["chunking"],
            include_samples=self.include_samples,
            sample_folder=self.sample_dir,
            **chunk_kw,
        )
        self._chunk_idx_by_id = {c.id: i for i, c in enumerate(self.chunks)}
        self.bm25 = BM25(self.chunks) if self.chunks else None
        self.dense = Dense(self.chunks, seed=self.cfg.get("seed", 0)) if self.chunks else None
        self.normalizer = CorpusNormalizer(self.chunks) if self.chunks else None
        self.minilm = (
            MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            if self.chunks and self.cfg["retriever"] in ("minilm", "hybrid_minilm", "weighted_hybrid_minilm")
            else None
        )

    def topics(self):
        """Return ordered unique topics present in indexed chunks."""
        preferred = ["Academics", "Exams", "Fees", "Hostel", "Placements"]
        found = {c.topic for c in self.chunks if c.topic}
        ordered = [t for t in preferred if t in found]
        extras = sorted(found - set(ordered))
        return ["All"] + ordered + extras

    def batches(self):
        """Return sorted distinct regulation years present in indexed chunks."""
        years = {
            getattr(c, "regulation_year", "All")
            for c in self.chunks
            if getattr(c, "regulation_year", "All") not in ("", "All")
        }
        return sorted(years)

    # ---------- retrieval ----------
    def _rank_candidates(self, query, allowed, pool=None):
        pool = pool or self.cfg.get("pool_size", 10)
        mode = self.cfg["retriever"]
        eff_query = rewrite_query(query) if self.cfg.get("query_rewrite") else query
        neural_q = f"{self.cfg.get('query_prefix', '')}{eff_query}".strip()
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
            ids = rank(self.minilm.scores(neural_q))
        elif mode == "hybrid_minilm":
            if self.minilm is None:
                self.minilm = MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            m = self.minilm.scores(neural_q)
            ids = [i for i, _ in rrf([rank(b), rank(m)]).most_common(pool)]
        elif mode == "weighted_hybrid_minilm":
            if self.minilm is None:
                self.minilm = MiniLMDense(self.chunks, cache_dir=self.cfg.get("cache_dir", "data/cache"))
            m = self.minilm.scores(neural_q)
            alpha = float(self.cfg.get("fusion_alpha", 0.5))
            blended = alpha * minmax_norm(b) + (1.0 - alpha) * minmax_norm(m)
            ids = rank(blended)
        else:
            ids = [i for i, _ in rrf([rank(b), rank(d)]).most_common(pool)]

        rerank_mode = self.cfg["rerank"]
        if rerank_mode == "cross_encoder":
            ids = cross_encoder_rerank(eff_query, ids, self.chunks)
        elif rerank_mode:
            ids = rerank_chunks(eff_query, ids, self.chunks)
        return ids

    def retrieve(self, query, k=None, topic=None, batch=None, return_pool=False):
        if not self.chunks:
            return ([], []) if return_pool else []
        eff_q = query
        if self.cfg.get("typo_normalize", True) and self.normalizer:
            eff_q, _ = self.normalizer.normalize_query(query)
        query = eff_q
        k = k or self.cfg["top_k"]
        pool = int(self.cfg.get("pool_size", 10))

        if topic and topic.strip().lower() != "all":
            want = topic.strip().lower()
            allowed = [i for i, c in enumerate(self.chunks) if c.topic.lower() == want]
            if not allowed:
                return ([], []) if return_pool else []
        else:
            allowed = list(range(len(self.chunks)))

        eff_batch = normalize_batch(batch) or query_mentions_batch(query)
        all_ids = self._rank_candidates(query, allowed, pool=pool)
        if eff_batch:
            batch_allowed = [
                i
                for i in allowed
                if getattr(self.chunks[i], "regulation_year", "All") in (eff_batch, "All", "")
            ]
            ids_batch = self._rank_candidates(query, batch_allowed, pool=pool) if batch_allowed else []
            top_batch_cov = max((coverage(query, self.chunks[i].text) for i in ids_batch[:k]), default=0.0)
            top_batch_rr = rerank_score(query, self.chunks[ids_batch[0]].text) if ids_batch else 0.0
            top_all_rr = rerank_score(query, self.chunks[all_ids[0]].text) if all_ids else 0.0
            exact_batch_hit = any(
                getattr(self.chunks[i], "regulation_year", "All") == eff_batch
                and coverage(query, self.chunks[i].text) >= self.cfg["min_coverage"]
                for i in ids_batch[:k]
            )
            competitive = top_batch_rr >= (top_all_rr - 0.15)
            if ids_batch and top_batch_cov >= self.cfg["min_coverage"] and (exact_batch_hit or competitive):
                # Prefer exact matching regulation_year chunks ahead of general "All" chunks when both match well
                ids = sorted(
                    ids_batch,
                    key=lambda idx: (
                        0
                        if (
                            getattr(self.chunks[idx], "regulation_year", "All") == eff_batch
                            and coverage(query, self.chunks[idx].text) >= self.cfg["min_coverage"]
                        )
                        else 1
                    ),
                )
            else:
                ids = all_ids
        else:
            ids = all_ids

        top_k_chunks = [self.chunks[i] for i in ids[:k]]
        if return_pool:
            return top_k_chunks, [self.chunks[i] for i in ids]
        return top_k_chunks

    # ---------- generation helpers ----------
    def _extractive(self, query, ctx):
        return extractive_answer(query, ctx, chunking=self.cfg["chunking"])

    def _cited_extractive(self, query, ctx):
        return cited_extractive_answer(query, ctx, chunking=self.cfg["chunking"])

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
                "regulation_year": getattr(c, "regulation_year", "All"),
                "programme": getattr(c, "programme", "All"),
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
                    "regulation_year": getattr(c, "regulation_year", "All"),
                    "programme": getattr(c, "programme", "All"),
                }
            )
        return docs

    def _build_why_this_answer(
        self,
        query,
        ctx,
        eff_batch,
        top_cov,
        top_rerank,
        decision,
        reason,
        citations=None,
        typo_edits=None,
    ):
        b_scores = self.bm25.scores(query) if (self.bm25 and ctx) else None
        d_scores = self.dense.scores(query) if (self.dense and ctx) else None
        chunk_rows = []
        for rank, c in enumerate(ctx or [], start=1):
            cidx = self._chunk_idx_by_id.get(c.id)
            bm25_val = round(float(b_scores[cidx]), 4) if (b_scores is not None and cidx is not None) else 0.0
            dense_val = round(float(d_scores[cidx]), 4) if (d_scores is not None and cidx is not None) else 0.0
            chunk_rows.append(
                {
                    "rank": rank,
                    "chunk_id": c.id,
                    "doc": c.doc,
                    "title": c.title or c.doc,
                    "page": getattr(c, "page", 1),
                    "regulation_year": getattr(c, "regulation_year", "All"),
                    "programme": getattr(c, "programme", "All"),
                    "coverage_score": round(coverage(query, c.text), 4),
                    "rerank_score": round(rerank_score(query, c.text), 4),
                    "bm25_score": bm25_val,
                    "dense_score": dense_val,
                    "text_preview": c.text[:260],
                }
            )
        reg_tags = sorted(
            {
                f"{getattr(c, 'regulation_year', 'All')} ({getattr(c, 'programme', 'All')})"
                for c in (ctx or [])
            }
        )
        highlighted = [
            {
                "n": cit.get("n"),
                "doc": cit.get("doc"),
                "page": cit.get("page", 1),
                "evidence_sentence": cit.get("evidence_sentence", ""),
            }
            for cit in (citations or [])
        ]
        return {
            "abstain_decision": decision,
            "abstain_reason": reason,
            "min_coverage_threshold": float(self.cfg["min_coverage"]),
            "min_score_threshold": float(self.cfg.get("min_score", 0.0)),
            "top_coverage": round(float(top_cov), 4),
            "top_rerank": round(float(top_rerank), 4),
            "applied_batch": eff_batch or "All",
            "regulation_tags": reg_tags,
            "typo_corrections": list(typo_edits or []),
            "chunk_scores": chunk_rows,
            "highlighted_evidence": highlighted,
        }

    def ask(self, query, topic=None, batch=None, require_batch_when_specific=False, use_llm=None):
        """Retrieve relevant chunks, apply batch & abstention gates, and generate an answer."""
        t0 = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        raw_query = query
        typo_edits = []
        if self.cfg.get("typo_normalize", True) and self.normalizer:
            query, typo_edits = self.normalizer.normalize_query(raw_query)
        eff_batch = normalize_batch(batch) or query_mentions_batch(query)
        ctx, pool_ctx = self.retrieve(query, topic=topic, batch=batch, return_pool=True)
        top_cov = max((coverage(query, c.text) for c in ctx), default=0.0)
        top_rerank = max((rerank_score(query, c.text) for c in ctx), default=0.0)

        if not ctx or top_cov < self.cfg["min_coverage"] or top_rerank < self.cfg.get("min_score", 0.0):
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            conf = calibrate_confidence(top_cov, top_rerank, has_conflict=False, abstained=True)
            abstain_reason = (
                "No chunks matched the active topic/batch filter."
                if not ctx
                else f"Top coverage ({top_cov:.2f}) or rerank ({top_rerank:.2f}) fell below threshold ({self.cfg['min_coverage']:.2f} / {self.cfg.get('min_score', 0.0):.2f})."
            )
            why = self._build_why_this_answer(
                query,
                ctx,
                eff_batch,
                top_cov,
                top_rerank,
                "abstained",
                abstain_reason,
                citations=[],
                typo_edits=typo_edits,
            )
            return dict(
                answer="I don't know. The public documents do not cover this.",
                abstained=True,
                needs_batch=False,
                available_batches=self.batches(),
                applied_batch=eff_batch,
                batch_note="",
                typo_corrections=typo_edits,
                sources=[],
                source_docs=[],
                citations=[],
                conflicts=[],
                freshness=assess_freshness([]),
                confidence=conf,
                calendar_events=[],
                no_answer_help=build_no_answer_help(query, self),
                why_this_answer=why,
                followup_suggestions=[],
                context=ctx,
                retrieved_context=ctx,
                latency=latency_ms,
                request_id=request_id,
                tokens=0,
                cost_usd=0.0,
            )

        ctx_years = sorted(
            {
                getattr(c, "regulation_year", "All")
                for c in ctx
                if getattr(c, "regulation_year", "All") not in ("", "All")
                and coverage(query, c.text) >= self.cfg["min_coverage"]
            }
        )
        all_ctx_years = sorted(
            {
                getattr(c, "regulation_year", "All")
                for c in ctx
                if getattr(c, "regulation_year", "All") not in ("", "All")
            }
        )
        if eff_batch is None and (
            len(ctx_years) >= 2 or (require_batch_when_specific and len(all_ctx_years) >= 1)
        ):
            opts = ctx_years if len(ctx_years) >= 2 else (all_ctx_years or self.batches())
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return dict(
                answer=(
                    "Which admission batch are you in? SRMIST rules and schedules can differ by regulation year. "
                    f"Please choose your batch ({', '.join(sorted(set(opts) | {'2024', '2025'})) if len(opts) == 1 else ', '.join(opts)}) so I pick the matching document."
                ),
                abstained=False,
                needs_batch=True,
                available_batches=opts,
                applied_batch=None,
                batch_note="",
                sources=[],
                source_docs=[],
                citations=[],
                conflicts=[],
                freshness=assess_freshness([]),
                confidence=calibrate_confidence(top_cov, top_rerank, has_conflict=False, abstained=True),
                calendar_events=[],
                no_answer_help=None,
                why_this_answer=self._build_why_this_answer(
                    query,
                    ctx,
                    eff_batch,
                    top_cov,
                    top_rerank,
                    "needs_batch",
                    "Query matched year-specific regulations; batch selection requested before answering.",
                    citations=[],
                    typo_edits=typo_edits,
                ),
                followup_suggestions=[],
                context=[],
                retrieved_context=ctx,
                latency=latency_ms,
                request_id=request_id,
                tokens=0,
                cost_usd=0.0,
            )

        batch_note = ""
        if eff_batch and ctx:
            top_year = getattr(ctx[0], "regulation_year", "All")
            if top_year not in ("", "All", eff_batch):
                prog = getattr(ctx[0], "programme", "All")
                batch_note = (
                    f"Note: No {eff_batch}-specific {prog} document is indexed yet; "
                    f"showing the closest available document ({top_year} {prog}). Confirm with your department if regulations changed."
                )

        # Conflict check across top retrieved chunks and high-relevance candidates
        scan_chunks = list(ctx)
        seen_ids = {c.id for c in scan_chunks}
        for pc in pool_ctx[:6]:
            if pc.id not in seen_ids and coverage(query, pc.text) >= self.cfg["min_coverage"]:
                scan_chunks.append(pc)
                seen_ids.add(pc.id)
        conflicts = detect_conflicts(query, scan_chunks)
        conf = calibrate_confidence(top_cov, top_rerank, has_conflict=bool(conflicts), abstained=False)

        client = self.llm_client or LLMClient()
        force_offline = os.getenv("RAG_OFFLINE", "").strip().lower() in ("1", "true", "yes")
        if use_llm is None:
            use_llm_flag = client.is_enabled() and not force_offline
        else:
            use_llm_flag = bool(use_llm) and client.is_enabled() and not force_offline
        if use_llm_flag:
            llm_out = strict_llm_answer(query, scan_chunks if conflicts else ctx, client=client)
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            if llm_out["abstained"]:
                why = self._build_why_this_answer(
                    query,
                    ctx,
                    eff_batch,
                    top_cov,
                    top_rerank,
                    "abstained",
                    "LLM judged retrieved chunks insufficient to answer strictly.",
                    citations=[],
                    typo_edits=typo_edits,
                )
                return dict(
                    answer=llm_out["answer"],
                    abstained=True,
                    needs_batch=False,
                    available_batches=self.batches(),
                    applied_batch=eff_batch,
                    batch_note="",
                    sources=[],
                    source_docs=[],
                    citations=[],
                    conflicts=[],
                    freshness=assess_freshness([]),
                    confidence=calibrate_confidence(top_cov, top_rerank, has_conflict=False, abstained=True),
                    calendar_events=[],
                    no_answer_help=build_no_answer_help(query, self),
                    why_this_answer=why,
                    followup_suggestions=[],
                    context=ctx,
                    retrieved_context=ctx,
                    latency=latency_ms,
                    request_id=request_id,
                    tokens=llm_out["tokens"],
                    cost_usd=llm_out["cost_usd"],
                )
            used_ctx = scan_chunks if conflicts else ctx
            cal_events = (
                extract_calendar_for_query(query, docs_dir=self.docs_dir)[0]
                if any("calendar" in c.doc.lower() for c in used_ctx)
                else []
            )
            why = self._build_why_this_answer(
                query,
                used_ctx,
                eff_batch,
                top_cov,
                top_rerank,
                "answered",
                f"Coverage ({top_cov:.2f}) and rerank ({top_rerank:.2f}) cleared gates; strict LLM cited retrieved chunks.",
                citations=llm_out.get("citations", []),
                typo_edits=typo_edits,
            )
            return dict(
                answer=llm_out["answer"],
                abstained=False,
                needs_batch=False,
                available_batches=self.batches(),
                applied_batch=eff_batch,
                batch_note=batch_note,
                typo_corrections=typo_edits,
                sources=self._chunk_sources(used_ctx),
                source_docs=self._unique_source_docs(used_ctx),
                citations=llm_out.get("citations", []),
                conflicts=conflicts,
                freshness=assess_freshness(used_ctx),
                confidence=conf,
                calendar_events=cal_events,
                no_answer_help=None,
                why_this_answer=why,
                followup_suggestions=build_followup_suggestions(query, used_ctx),
                context=used_ctx,
                retrieved_context=ctx,
                latency=latency_ms,
                request_id=request_id,
                tokens=llm_out["tokens"],
                cost_usd=llm_out["cost_usd"],
            )

        if conflicts:
            cited_out = build_conflict_answer(conflicts, scan_chunks)
            cited_ids = {c["chunk_id"] for c in cited_out["citations"]}
            cited_ctx = [c for c in scan_chunks if c.id in cited_ids] or scan_chunks
            out_ctx = cited_ctx
        else:
            cited_out = self._cited_extractive(query, ctx)
            cited_ids = {c["chunk_id"] for c in cited_out["citations"]}
            cited_ctx = [c for c in ctx if c.id in cited_ids] or ctx
            out_ctx = ctx
        cal_events = []
        answer_text = cited_out["answer"]
        if any("calendar" in c.doc.lower() for c in ctx):
            cal_events, cal_summary = extract_calendar_for_query(query, docs_dir=self.docs_dir)
            if cal_events and cal_summary and not conflicts:
                answer_text = f"{cal_summary} [1]"
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        why = self._build_why_this_answer(
            query,
            out_ctx,
            eff_batch,
            top_cov,
            top_rerank,
            "answered",
            f"Coverage ({top_cov:.2f} >= {self.cfg['min_coverage']:.2f}) and rerank ({top_rerank:.2f} >= {self.cfg.get('min_score', 0.0):.2f}) cleared abstention gates.",
            citations=cited_out["citations"],
            typo_edits=typo_edits,
        )
        return dict(
            answer=answer_text,
            abstained=False,
            needs_batch=False,
            available_batches=self.batches(),
            applied_batch=eff_batch,
            batch_note=batch_note,
            sources=self._chunk_sources(cited_ctx),
            source_docs=self._unique_source_docs(cited_ctx),
            citations=cited_out["citations"],
            conflicts=conflicts,
            freshness=assess_freshness(cited_ctx),
            confidence=conf,
            calendar_events=cal_events,
            no_answer_help=None,
            why_this_answer=why,
            followup_suggestions=build_followup_suggestions(query, cited_ctx),
            context=out_ctx,
            retrieved_context=ctx,
            latency=latency_ms,
            request_id=request_id,
            tokens=0,
            cost_usd=0.0,
        )
