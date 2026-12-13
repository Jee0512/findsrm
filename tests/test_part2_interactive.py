"""Tests for Part 2 Interactive Features: Compare mode, Why-this-answer, and Interactive Evaluation Explorer."""
from fastapi.testclient import TestClient

from app.api import app
from src.pipeline import RAG


def test_why_this_answer_in_pipeline_and_ask(monkeypatch):
    monkeypatch.setenv("RAG_OFFLINE", "1")
    rag = RAG()
    res = rag.ask("What is minimum attendance required in MCA regulations?", batch="2020")
    why = res.get("why_this_answer")
    assert why is not None
    assert why["abstain_decision"] == "answered"
    assert "min_coverage_threshold" in why
    assert "min_score_threshold" in why
    assert why["top_coverage"] >= why["min_coverage_threshold"]
    assert why["applied_batch"] == "2020"
    assert len(why["chunk_scores"]) >= 1
    first_chunk = why["chunk_scores"][0]
    for key in ("rank", "chunk_id", "doc", "page", "coverage_score", "rerank_score", "bm25_score", "dense_score"):
        assert key in first_chunk
    assert len(why["highlighted_evidence"]) >= 1

    res_abstain = rag.ask("What is the cafeteria menu on Fridays?")
    assert res_abstain["abstained"] is True
    assert res_abstain["why_this_answer"]["abstain_decision"] == "abstained"

    client = TestClient(app)
    r = client.post("/ask", json={"question": "What is the minimum attendance in MCA?", "batch": "2020"})
    assert r.status_code == 200
    body = r.json()
    assert "why_this_answer" in body
    assert body["why_this_answer"]["abstain_decision"] == "answered"


def test_compare_endpoint_and_offline_llm_handling(monkeypatch):
    monkeypatch.setenv("RAG_OFFLINE", "1")
    client = TestClient(app)

    r_bad = client.post(
        "/compare",
        json={"question": "What is minimum attendance?", "configs": ["keyword_only"]},
    )
    assert r_bad.status_code == 422

    r = client.post(
        "/compare",
        json={
            "question": "What is the minimum attendance percentage in MCA?",
            "batch": "2020",
            "configs": ["keyword_only", "hybrid_reranker", "llm_rag"],
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert len(data["comparisons"]) == 3
    by_id = {c["config_id"]: c for c in data["comparisons"]}
    assert by_id["keyword_only"]["status"] == "measured"
    assert by_id["hybrid_reranker"]["status"] == "measured"
    assert by_id["llm_rag"]["status"] == "NOT YET RUN"
    assert by_id["hybrid_reranker"]["why_this_answer"] is not None
    assert "confidence" in by_id["hybrid_reranker"]
    assert "latency_ms" in by_id["hybrid_reranker"]


def test_interactive_evaluation_and_csv_export(monkeypatch):
    monkeypatch.setenv("RAG_OFFLINE", "1")
    client = TestClient(app)
    r = client.get("/api/evaluation")
    assert r.status_code == 200
    data = r.json()
    assert "interactive_rows" in data and len(data["interactive_rows"]) > 50
    assert "fair_baselines" in data and data["fair_baselines"] is not None
    assert "neural_diagnosis" in data and data["neural_diagnosis"] is not None
    assert "error_analysis_v2" in data and data["error_analysis_v2"] is not None

    csv_resp = client.get("/api/evaluation/export.csv?category=multi-fact")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    text = csv_resp.text
    assert "config,index,question_category,passed" in text
    assert "multi-fact" in text


def test_frontend_contains_interactive_v1_1_hooks():
    client = TestClient(app)
    html = client.get("/").text
    js = client.get("/static/app.js").text
    assert 'id="compare-mode-toggle"' in html
    assert 'id="compare-config-bar"' in html
    assert "Why this answer" in js
    assert 'id="eval-config-filter"' in js
    assert 'id="eval-category-filter"' in js
    assert 'id="eval-download-csv-btn"' in js
    assert 'id="failure-inspector-panel"' in js
