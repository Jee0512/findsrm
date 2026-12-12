"""Tier 1 Item 2 tests: 1-3 sentence cited answers, exact evidence spans, and citation verification."""
import re

from src.chunking import Chunk
from src.generate import cited_extractive_answer, strict_llm_answer, verify_citations_contain_evidence
from src.llm import FakeLLMProvider, LLMClient
from src.pipeline import RAG


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def test_cited_extractive_answer_is_concise_and_highlighted():
    rag = RAG(docs_dir="data/docs", include_samples=False)
    ctx = rag.retrieve("What is the summer internship duration requirement in SRMIST MCA Academic Regulations 2020?", batch="2020")
    out = cited_extractive_answer(
        "What is the summer internship duration requirement in SRMIST MCA Academic Regulations 2020?",
        ctx,
        chunking="paragraph",
    )
    assert 1 <= len(out["citations"]) <= 3
    assert "[1]" in out["answer"]
    assert "4 to 6 weeks" in out["answer"]
    # Off-topic enrollment / break-in-studies filler chunks must NOT be dumped into an internship answer
    assert "Enrolment After Break in Studies" not in out["answer"]
    assert "Eligibility for Enrolment" not in out["answer"]

    chunk_by_id = {c.id: c for c in ctx}
    for cit in out["citations"]:
        assert cit["doc"] and cit["page"] >= 1 and cit["url"].startswith("https://")
        assert cit["passage_text"][cit["highlight_start"] : cit["highlight_end"]] == cit["evidence_sentence"]
        assert _norm(cit["evidence_sentence"]) in _norm(chunk_by_id[cit["chunk_id"]].text)

    assert verify_citations_contain_evidence(out["citations"], ctx) is True


def test_strict_llm_answer_builds_verified_citations(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    chunks = [
        Chunk(
            id="mca#17",
            doc="mca_pg_regulations.md",
            title="SRMIST MCA Academic Regulations 2020",
            url="https://webstor.srmist.edu.in/web_assets/downloads/2023/mca-regulation-2020.pdf",
            page=18,
            regulation_year="2020",
            programme="MCA",
            text="SRMIST MCA Academic Regulations 2020: A student must maintain an attendance record of at least 75% in all courses added together. Condonation is capped at 10%.",
        )
    ]

    def fake_handler(system, user, model, max_tokens):
        return "Students must maintain at least 75% attendance across all courses [1]."

    client = LLMClient(
        provider="fake",
        usage_path=str(tmp_path / "usage.jsonl"),
        fake_provider=FakeLLMProvider(handler=fake_handler),
    )
    out = strict_llm_answer("What is the minimum attendance?", chunks, client=client)
    assert out["abstained"] is False
    assert len(out["citations"]) == 1
    cit = out["citations"][0]
    assert cit["n"] == 1
    assert "75%" in cit["evidence_sentence"]
    assert cit["passage_text"][cit["highlight_start"] : cit["highlight_end"]] == cit["evidence_sentence"]
    assert verify_citations_contain_evidence(out["citations"], chunks) is True
