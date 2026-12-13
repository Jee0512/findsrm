"""FastAPI backend for FindSRM: serves API endpoints and the /static SPA UI.

Run: uvicorn app.api:app --reload
"""
from collections import defaultdict, deque
import copy
import csv
import io
import json
import logging
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.eval_llm import classify_llm_error
from src.evaluate import load_golden
from src.guard import check_user_question
from src.doc_gaps import compute_document_gaps
from src.llm import LLMClient
from src.pipeline import RAG, resolve_followup_query
from src.review_feedback import load_feedback, summarize_feedback

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("findsrm.api")

FEEDBACK_PATH = os.getenv("FEEDBACK_PATH", "data/feedback.jsonl")
RESULTS_DIR = os.getenv("RESULTS_DIR", "results")
RATE_LIMIT_MAX = int(os.getenv("RATE_LIMIT_MAX", "20"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")


class RuntimeMetrics:
    """Thread-safe in-memory counters and bounded latency quantiles for /metrics."""

    def __init__(self, window_size: int = 1000):
        self._lock = threading.Lock()
        self._window_size = window_size
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self.started_at = time.monotonic()
            self.requests_total = 0
            self.abstained_total = 0
            self.rejected_total = 0
            self.rate_limited_total = 0
            self.feedback_up = 0
            self.feedback_down = 0
            self.latencies_ms: deque[float] = deque(maxlen=self._window_size)

    def record_ask(self, abstained: bool, latency_ms: float) -> None:
        with self._lock:
            self.requests_total += 1
            if abstained:
                self.abstained_total += 1
            self.latencies_ms.append(float(latency_ms))

    def record_reject(self) -> None:
        with self._lock:
            self.rejected_total += 1

    def record_rate_limit(self) -> None:
        with self._lock:
            self.rate_limited_total += 1

    def record_feedback(self, rating: str) -> None:
        with self._lock:
            if rating == "up":
                self.feedback_up += 1
            else:
                self.feedback_down += 1

    @staticmethod
    def _percentile(sorted_vals: list[float], pct: float) -> float:
        if not sorted_vals:
            return 0.0
        idx = min(len(sorted_vals) - 1, max(0, int((pct / 100.0) * len(sorted_vals) + 0.999999) - 1))
        return round(sorted_vals[idx], 2)

    def snapshot(self) -> dict:
        with self._lock:
            vals = sorted(self.latencies_ms)
            avg_ms = round(sum(vals) / len(vals), 2) if vals else 0.0
            return {
                "requests_total": self.requests_total,
                "abstained_total": self.abstained_total,
                "abstain_rate": round(self.abstained_total / self.requests_total, 4) if self.requests_total else 0.0,
                "rejected_total": self.rejected_total,
                "rate_limited_total": self.rate_limited_total,
                "feedback_up": self.feedback_up,
                "feedback_down": self.feedback_down,
                "p50_ms": self._percentile(vals, 50),
                "p95_ms": self._percentile(vals, 95),
                "avg_ms": avg_ms,
                "uptime_s": round(time.monotonic() - self.started_at, 1),
            }


runtime_metrics = RuntimeMetrics()


def reset_runtime_metrics() -> None:
    """Reset runtime counters/latencies (used by API tests)."""
    runtime_metrics.reset()


class SlidingWindowRateLimiter:
    """Thread-safe per-IP sliding window rate limiter."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, client_ip: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._hits[client_ip]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - q[0])))
                runtime_metrics.record_rate_limit()
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded (max 20 requests per minute). Please wait a moment.",
                    headers={"Retry-After": str(retry_after)},
                )
            q.append(now)


rate_limiter = SlidingWindowRateLimiter(RATE_LIMIT_MAX, RATE_LIMIT_WINDOW)


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(request: Request) -> None:
    rate_limiter.check(_client_ip(request))


app = FastAPI(
    title="FindSRM API",
    description="Unofficial student-built RAG assistant for SRMIST public documents.",
    version="1.0.0",
)

cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

rag = RAG()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    topic: Optional[str] = Field(default=None, max_length=64)
    batch: Optional[str] = Field(default=None, max_length=32)
    history: list[dict] = Field(default_factory=list)


class SourceOut(BaseModel):
    title: str
    url: str = ""
    updated: str = ""
    topic: str = ""
    id: str = ""
    page: int = 1
    regulation_year: str = "All"
    programme: str = "All"


class ContextChunkOut(BaseModel):
    id: str
    title: str = ""
    topic: str = ""
    url: str = ""
    updated: str = ""
    page: int = 1
    regulation_year: str = "All"
    programme: str = "All"
    text: str


class CitationOut(BaseModel):
    n: int
    chunk_id: str
    doc: str
    title: str = ""
    page: int = 1
    url: str = ""
    updated: str = ""
    regulation_year: str = "All"
    programme: str = "All"
    evidence_sentence: str
    passage_text: str
    highlight_start: int
    highlight_end: int


class ConflictVersionOut(BaseModel):
    chunk_idx: int
    chunk_id: str
    doc: str
    title: str = ""
    page: int = 1
    url: str = ""
    updated: str = ""
    regulation_year: str = "All"
    programme: str = "All"
    values: list[str] = Field(default_factory=list)
    sentence: str = ""


class ConflictOut(BaseModel):
    summary: str
    overlap: float
    versions: list[ConflictVersionOut] = Field(default_factory=list)


class StaleSourceOut(BaseModel):
    doc: str
    title: str = ""
    updated: str = ""
    age_days: int = 0


class FreshnessOut(BaseModel):
    latest_updated: str = ""
    oldest_updated: str = ""
    max_age_days: int = 0
    stale_limit_days: int = 180
    is_stale: bool = False
    stale_sources: list[StaleSourceOut] = Field(default_factory=list)
    warning: str = ""


class ConfidenceOut(BaseModel):
    level: Literal["High", "Medium", "Low"] = "Low"
    score: float = 0.0
    coverage: float = 0.0
    rerank: float = 0.0
    reason: str = ""


class AskResponse(BaseModel):
    answer: str
    abstained: bool
    needs_batch: bool = False
    available_batches: list[str] = Field(default_factory=list)
    applied_batch: Optional[str] = None
    batch_note: str = ""
    sources: list[SourceOut]
    citations: list[CitationOut] = Field(default_factory=list)
    conflicts: list[ConflictOut] = Field(default_factory=list)
    freshness: FreshnessOut = Field(default_factory=FreshnessOut)
    confidence: ConfidenceOut = Field(default_factory=ConfidenceOut)
    calendar_events: list[dict] = Field(default_factory=list)
    no_answer_help: Optional[dict] = None
    why_this_answer: Optional[dict] = None
    followup_suggestions: list[str] = Field(default_factory=list)
    resolved_query: Optional[str] = None
    context: list[ContextChunkOut]
    latency_ms: float
    request_id: str


COMPARE_CONFIGS = {
    "keyword_only": {"label": "Keyword Only (BM25)", "retriever": "bm25", "rerank": False, "use_llm": False},
    "hybrid": {"label": "Hybrid (BM25 + SVD)", "retriever": "hybrid", "rerank": False, "use_llm": False},
    "hybrid_reranker": {"label": "Hybrid + Reranker", "retriever": "hybrid", "rerank": True, "use_llm": False},
    "offline_extractive": {"label": "Offline Extractive (Final)", "retriever": "hybrid", "rerank": True, "use_llm": False},
    "llm_rag": {"label": "LLM RAG (Hybrid + Gemini)", "retriever": "hybrid", "rerank": True, "use_llm": True},
}


class CompareRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    topic: Optional[str] = Field(default=None, max_length=64)
    batch: Optional[str] = Field(default=None, max_length=32)
    configs: list[str] = Field(default_factory=lambda: ["keyword_only", "hybrid_reranker", "offline_extractive"], min_length=2, max_length=3)


class FeedbackRequest(BaseModel):
    request_id: str = Field(..., min_length=1, max_length=100)
    rating: Literal["up", "down"]
    comment: Optional[str] = Field(default=None, max_length=1000)
    question: Optional[str] = Field(default=None, max_length=500)
    topic: Optional[str] = Field(default=None, max_length=64)
    batch: Optional[str] = Field(default=None, max_length=32)
    abstained: Optional[bool] = None


def _run_ask_pipeline(payload: AskRequest) -> AskResponse:
    question = payload.question.strip()
    ok, reason = check_user_question(question)
    if not ok:
        runtime_metrics.record_reject()
        status = 422 if reason == "Question must not be empty." else 400
        raise HTTPException(status_code=status, detail=reason)

    last_turn = payload.history[-1] if payload.history and isinstance(payload.history[-1], dict) else {}
    eff_topic = payload.topic if payload.topic is not None else last_turn.get("topic")
    eff_batch = payload.batch if payload.batch is not None else last_turn.get("batch")
    eff_query = resolve_followup_query(question, payload.history)

    out = rag.ask(
        eff_query,
        topic=eff_topic,
        batch=eff_batch,
        require_batch_when_specific=(eff_batch is None),
    )
    request_id = out["request_id"]
    latency_ms = out["latency"]
    runtime_metrics.record_ask(out["abstained"], latency_ms)

    sources = [
        SourceOut(
            title=s["title"],
            url=s.get("url", ""),
            updated=s.get("updated", ""),
            topic=s.get("topic", ""),
            id=s.get("id", ""),
            page=s.get("page", 1),
            regulation_year=s.get("regulation_year", "All"),
            programme=s.get("programme", "All"),
        )
        for s in out["source_docs"]
    ]
    context = [
        ContextChunkOut(
            id=c.id,
            title=c.title or c.doc,
            topic=c.topic,
            url=c.url,
            updated=c.updated,
            page=getattr(c, "page", 1),
            regulation_year=getattr(c, "regulation_year", "All"),
            programme=getattr(c, "programme", "All"),
            text=c.text,
        )
        for c in out["context"]
    ]

    logger.info(
        "request_id=%s topic=%s batch=%s abstained=%s needs_batch=%s latency_ms=%.1f question=%r",
        request_id,
        eff_topic or "All",
        eff_batch or "None",
        out["abstained"],
        out.get("needs_batch", False),
        latency_ms,
        question[:120],
    )

    citations = [CitationOut(**cit) for cit in out.get("citations", [])]
    conflicts = [ConflictOut(**cf) for cf in out.get("conflicts", [])]
    freshness = FreshnessOut(**(out.get("freshness") or {}))
    confidence = ConfidenceOut(**(out.get("confidence") or {}))

    return AskResponse(
        answer=out["answer"],
        abstained=out["abstained"],
        needs_batch=out.get("needs_batch", False),
        available_batches=out.get("available_batches", []),
        applied_batch=out.get("applied_batch"),
        batch_note=out.get("batch_note", ""),
        sources=sources,
        citations=citations,
        conflicts=conflicts,
        freshness=freshness,
        confidence=confidence,
        calendar_events=out.get("calendar_events", []),
        no_answer_help=out.get("no_answer_help"),
        why_this_answer=out.get("why_this_answer"),
        followup_suggestions=out.get("followup_suggestions", []),
        resolved_query=eff_query if eff_query != question else None,
        context=context,
        latency_ms=latency_ms,
        request_id=request_id,
    )


@app.post("/ask", response_model=AskResponse, dependencies=[Depends(enforce_rate_limit)])
def ask(payload: AskRequest):
    return _run_ask_pipeline(payload)


def _format_compare_item(config_id: str, question: str, topic: Optional[str], batch: Optional[str]) -> dict:
    spec = COMPARE_CONFIGS.get(config_id)
    if not spec:
        raise HTTPException(status_code=422, detail=f"Unknown compare config: {config_id}")

    force_offline = os.getenv("RAG_OFFLINE", "").strip().lower() in ("1", "true", "yes")
    if spec["use_llm"]:
        probe_client = rag.llm_client or LLMClient()
        if force_offline or not probe_client.is_enabled():
            return {
                "config_id": config_id,
                "label": spec["label"],
                "status": "NOT YET RUN",
                "note": "Live LLM disabled (RAG_OFFLINE=1 or LLM_PROVIDER=none).",
                "answer": "NOT YET RUN in offline mode (requires enabled LLM provider).",
                "abstained": False,
                "sources": [],
                "citations": [],
                "confidence": {"level": "Low", "score": 0.0, "coverage": 0.0, "rerank": 0.0, "reason": "LLM disabled"},
                "latency_ms": 0.0,
                "why_this_answer": None,
            }

    engine = copy.copy(rag)
    engine.cfg = {**rag.cfg, "retriever": spec["retriever"], "rerank": spec["rerank"]}
    out = engine.ask(
        question,
        topic=topic,
        batch=batch,
        require_batch_when_specific=False,
        use_llm=spec["use_llm"],
    )
    return {
        "config_id": config_id,
        "label": spec["label"],
        "status": "measured",
        "note": "",
        "answer": out["answer"],
        "abstained": out["abstained"],
        "sources": out.get("source_docs", []),
        "citations": out.get("citations", []),
        "confidence": out.get("confidence", {}),
        "latency_ms": out["latency"],
        "why_this_answer": out.get("why_this_answer"),
    }


@app.post("/compare", dependencies=[Depends(enforce_rate_limit)])
def compare(payload: CompareRequest):
    question = payload.question.strip()
    ok, reason = check_user_question(question)
    if not ok:
        runtime_metrics.record_reject()
        raise HTTPException(status_code=400, detail=reason)
    if len(payload.configs) < 2 or len(payload.configs) > 3:
        raise HTTPException(status_code=422, detail="Select 2 or 3 configurations to compare.")
    results = [_format_compare_item(cid, question, payload.topic, payload.batch) for cid in payload.configs]
    return {"question": question, "comparisons": results}


@app.post("/ask/stream", dependencies=[Depends(enforce_rate_limit)])
def ask_stream(payload: AskRequest):
    resp = _run_ask_pipeline(payload)

    def _event_stream():
        yield f"event: status\ndata: {json.dumps({'status': 'retrieving'})}\n\n"
        words = resp.answer.split(" ")
        chunk_size = max(1, len(words) // 16)
        for idx in range(0, len(words), chunk_size):
            piece = " ".join(words[idx : idx + chunk_size])
            if idx + chunk_size < len(words):
                piece += " "
            yield f"event: token\ndata: {json.dumps({'token': piece})}\n\n"
        yield f"event: done\ndata: {json.dumps(resp.model_dump())}\n\n"

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/feedback", dependencies=[Depends(enforce_rate_limit)])
def feedback(payload: FeedbackRequest):
    record = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "request_id": payload.request_id,
        "rating": payload.rating,
        "comment": (payload.comment or "").strip() or None,
        "question": (payload.question or "").strip()[:500] or None,
        "topic": (payload.topic or "").strip() or "All",
        "batch": (payload.batch or "").strip() or None,
        "abstained": payload.abstained,
    }
    os.makedirs(os.path.dirname(FEEDBACK_PATH) or ".", exist_ok=True)
    with open(FEEDBACK_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    runtime_metrics.record_feedback(payload.rating)
    logger.info("feedback request_id=%s rating=%s", payload.request_id, payload.rating)
    return {"status": "ok", "request_id": payload.request_id}


def _read_json_if_exists(filename: str):
    path = os.path.join(RESULTS_DIR, filename)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@app.get("/privacy")
def privacy():
    return {
        "stores_personal_data": False,
        "uses_cookies": False,
        "offline_default": os.getenv("RAG_OFFLINE", "1").strip().lower() in ("1", "true", "yes"),
        "feedback_policy": "Optional thumbs-up/down feedback stores question, topic, rating, and comment with no IP address, email, or user account.",
        "disclaimer": "Unofficial student project. Not affiliated with SRMIST. Confirm critical rules with official SRMIST offices.",
    }


@app.get("/health")
def health():
    docs = {c.doc for c in rag.chunks}
    provider = os.getenv("LLM_PROVIDER", "none").strip().lower() or "none"
    force_offline = os.getenv("RAG_OFFLINE", "").strip().lower() in ("1", "true", "yes")
    offline = force_offline or provider == "none"
    return {
        "status": "ok",
        "chunks": len(rag.chunks),
        "docs": len(docs),
        "topics": rag.topics(),
        "batches": rag.batches(),
        "offline": offline,
        "llm_provider": "none" if offline else provider,
    }


@app.get("/topics")
def topics():
    return {"topics": rag.topics()}


@app.get("/batches")
def batches():
    indexed = rag.batches()
    options = sorted(set(indexed) | {"2020", "2024", "2025"})
    return {"indexed_batches": indexed, "selector_options": options}


@app.get("/metrics")
def metrics():
    return runtime_metrics.snapshot()


@app.get("/api/feedback/summary")
def feedback_summary():
    return summarize_feedback(load_feedback(FEEDBACK_PATH))


@app.get("/api/gaps")
def document_gaps():
    return compute_document_gaps(feedback_path=FEEDBACK_PATH)


def _collect_interactive_eval_rows(config: Optional[str] = None, category: Optional[str] = None) -> list[dict]:
    golden_path = os.path.join(os.path.dirname(RESULTS_DIR), "data", "golden.jsonl")
    if not os.path.isfile(golden_path):
        golden_path = "data/golden.jsonl"
    golden = load_golden(golden_path) if os.path.isfile(golden_path) else []
    golden_by_idx = {i: g for i, g in enumerate(golden)}

    rows_out = []
    off_res = _read_json_if_exists("results.json") or {}
    for idx, r in enumerate(off_res.get("per_question") or []):
        cause = None
        if not r.get("passed"):
            if not r.get("answerable"):
                cause = "out_of_scope_hallucination"
            elif r.get("abstained"):
                cause = "multi_fact_abstention" if r.get("category") == "multi-fact" else "single_fact_abstention"
            elif not r.get("recall_hit"):
                cause = "bad_retrieval_ranking"
            else:
                cause = r.get("failure_reason") or "extractive_span_miss"
        rows_out.append(
            {
                "config": "Offline Extractive (+ reranker)",
                "index": idx,
                "question": r.get("question", ""),
                "question_category": r.get("category", ""),
                "answerable": bool(r.get("answerable")),
                "passed": bool(r.get("passed")),
                "abstained": bool(r.get("abstained")),
                "recall_hit": r.get("recall_hit"),
                "answer_ok": r.get("answer_ok"),
                "citation_ok": r.get("citation_ok"),
                "expected_doc": r.get("expected_doc"),
                "expected_page": r.get("expected_page"),
                "expected_evidence": r.get("expected_evidence") or "(unanswerable — expected I don't know)",
                "retrieved_chunks": list(r.get("retrieved_chunks") or []),
                "answer": r.get("predicted_answer", ""),
                "failure_cause": cause,
                "latency_ms": r.get("latency_ms", 0.0),
            }
        )

    llm_files = [
        ("LLM RAG (Hybrid + heuristic)", "llm_rag_results.json"),
        ("LLM RAG (MiniLM + heuristic)", "llm_rag_minilm_heuristic.json"),
        ("LLM RAG (MiniLM + CrossEncoder)", "llm_rag_minilm_cross_encoder.json"),
        ("Single Full-Doc LLM", "llm_single_full_doc.json"),
        ("Permissive No-RAG LLM", "llm_norag_permissive.json"),
        ("Strict No-RAG LLM", "llm_norag_results.json"),
    ]
    for label, fname in llm_files:
        doc_json = _read_json_if_exists(fname) or {}
        for r in doc_json.get("rows") or []:
            idx = int(r.get("index", 0))
            g = golden_by_idx.get(idx, {})
            if r.get("retrieved_context"):
                ret = [f"{c.get('doc', '')} (p.{c.get('page', '?')}) [{c.get('id', '')}]" for c in r["retrieved_context"]]
            elif r.get("selected_doc"):
                ret = [r["selected_doc"]]
            else:
                ret = []
            cause = None
            if not r.get("passed"):
                cause = r.get("error_category") or classify_llm_error(r) or "mismatch_or_omission"
            rows_out.append(
                {
                    "config": label,
                    "index": idx,
                    "question": r.get("question", ""),
                    "question_category": r.get("category", g.get("category", "")),
                    "answerable": bool(r.get("answerable")),
                    "passed": bool(r.get("passed")),
                    "abstained": bool(r.get("abstained")),
                    "recall_hit": r.get("recall_hit"),
                    "answer_ok": r.get("answer_ok"),
                    "citation_ok": r.get("citation_ok"),
                    "expected_doc": r.get("expected_doc") or g.get("doc"),
                    "expected_page": r.get("expected_page") or g.get("page"),
                    "expected_evidence": r.get("expected_evidence") or g.get("evidence") or "(unanswerable — expected I don't know)",
                    "retrieved_chunks": ret,
                    "answer": r.get("answer", ""),
                    "failure_cause": cause,
                    "latency_ms": r.get("latency_ms", 0.0),
                }
            )

    if config and config != "all":
        rows_out = [r for r in rows_out if r["config"] == config]
    if category and category != "all":
        rows_out = [r for r in rows_out if r["question_category"] == category]
    return rows_out


@app.get("/api/evaluation")
def evaluation():
    return {
        "headline": _read_json_if_exists("headline_results.json"),
        "results": _read_json_if_exists("results.json"),
        "ablation": _read_json_if_exists("ablation.json"),
        "abstain_curve": _read_json_if_exists("abstain_curve.json"),
        "failures": _read_json_if_exists("failure_report.json"),
        "robustness": _read_json_if_exists("robustness.json"),
        "llm_eval": _read_json_if_exists("llm_eval.json"),
        "fair_baselines": _read_json_if_exists("fair_baselines.json"),
        "neural_diagnosis": _read_json_if_exists("neural_diagnosis.json"),
        "error_analysis_v2": _read_json_if_exists("error_analysis_v2.json"),
        "interactive_rows": _collect_interactive_eval_rows(),
        "tables": _read_json_if_exists("table_extraction.json"),
        "lighthouse": _read_json_if_exists("lighthouse.json"),
        "feedback_summary": summarize_feedback(load_feedback(FEEDBACK_PATH)),
        "doc_gaps": compute_document_gaps(feedback_path=FEEDBACK_PATH),
    }


@app.get("/api/evaluation/export.csv")
def export_evaluation_csv(
    config: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    failed_only: bool = Query(default=False),
):
    rows = _collect_interactive_eval_rows(config=config, category=category)
    if failed_only:
        rows = [r for r in rows if not r["passed"]]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "config",
            "index",
            "question_category",
            "passed",
            "abstained",
            "recall_hit",
            "answer_ok",
            "citation_ok",
            "failure_cause",
            "expected_doc",
            "expected_page",
            "latency_ms",
            "question",
            "expected_evidence",
            "retrieved_chunks",
            "answer",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["config"],
                r["index"],
                r["question_category"],
                r["passed"],
                r["abstained"],
                r["recall_hit"],
                r["answer_ok"],
                r["citation_ok"],
                r["failure_cause"] or "",
                r["expected_doc"] or "",
                r["expected_page"] or "",
                r["latency_ms"],
                r["question"],
                r["expected_evidence"],
                "; ".join(r["retrieved_chunks"]),
                r["answer"],
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="findsrm_evaluation_results.csv"'},
    )


if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.isfile(index_path):
        raise HTTPException(status_code=404, detail="Frontend not found.")
    return FileResponse(index_path)
