"""Stage 2 pytest suite: BM25, Dense, Hybrid (RRF), Reranker, topic filter, abstention, and RAG.ask contract."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pipeline import RAG
from src.rerank import rerank_chunks


def test_retrievers_bm25_dense_hybrid_and_rerank():
    for mode in ("bm25", "dense", "hybrid"):
        rag = RAG(docs_dir="data/docs", retriever=mode, rerank=(mode == "hybrid"))
        chunks = rag.retrieve("What is the minimum attendance required for end semester examination?")
        assert len(chunks) >= 1
        assert any("75%" in c.text for c in chunks), f"{mode} missed 75% attendance chunk"

    rag = RAG(docs_dir="data/docs", retriever="hybrid", rerank=True)
    ranked = rerank_chunks("minimum 80 credits for award of MCA degree", list(range(len(rag.chunks))), rag.chunks)
    assert "80" in rag.chunks[ranked[0]].text


def test_rag_ask_contract_and_clean_extractive_answer():
    rag = RAG(docs_dir="data/docs")
    out = rag.ask("What is the minimum attendance required to write the end semester examination?")
    for key in ("answer", "abstained", "sources", "context", "latency", "request_id"):
        assert key in out
    assert out["abstained"] is False
    assert "75%" in out["answer"]
    assert "No Content Page No" not in out["answer"]
    assert isinstance(out["latency"], float) and out["latency"] >= 0
    assert isinstance(out["request_id"], str) and len(out["request_id"]) >= 8
    assert len(out["sources"]) >= 1
    for src in out["sources"]:
        for field in ("title", "url", "updated", "chunk_id", "page"):
            assert field in src
        assert src["url"].startswith("https://")
        assert src["page"] >= 1


def test_topic_filter_and_abstention():
    rag = RAG(docs_dir="data/docs")

    # Matching topic works
    ok = rag.ask("What are the minimum learning credits for the award of the MCA degree?", topic="Academics")
    assert ok["abstained"] is False
    assert "80" in ok["answer"]

    # Unpopulated topic abstains cleanly
    mismatch = rag.ask("What is the minimum attendance required?", topic="Hostel")
    assert mismatch["abstained"] is True
    assert mismatch["sources"] == []

    # Out-of-scope questions abstain cleanly
    for q in (
        "What is the cafeteria menu on Fridays?",
        "What is the shuttle bus schedule from Tambaram?",
        "When is the cultural fest Milan scheduled?",
    ):
        res = rag.ask(q)
        assert res["abstained"] is True, f"Should have abstained on: {q}"
        assert res["sources"] == []
