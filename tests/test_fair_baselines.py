"""Tests for Part 1 Item 1: Permissive No-RAG & Single-Full-Doc LLM baselines and fabrication rate."""
from src.eval_llm import (
    classify_fabrication,
    run_norag_permissive_stage,
    run_single_full_doc_stage,
    summarize_fair_baselines,
)
from src.evaluate import load_golden
from src.generate import permissive_no_rag_answer, single_full_doc_answer
from src.llm import FakeLLMProvider, LLMClient


def test_fabrication_classifier_and_baseline_helpers(tmp_path):
    assert classify_fabrication({"answerable": True, "abstained": False, "answer_ok": False}) is True
    assert classify_fabrication({"answerable": True, "abstained": True, "answer_ok": False}) is False
    assert classify_fabrication({"answerable": True, "abstained": False, "answer_ok": True}) is False
    assert classify_fabrication({"answerable": False, "abstained": False}) is True
    assert classify_fabrication({"answerable": False, "abstained": True}) is False

    def handler(system, user, model, max_tokens):
        if "<full_document>" in user:
            return "The minimum attendance required is 75% [mca_pg_regulations.md]."
        return "SRMIST requires 80% attendance in all courses."

    client = LLMClient(
        provider="fake",
        model="fake-v1",
        cache_dir=str(tmp_path / "cache"),
        usage_path=str(tmp_path / "usage.jsonl"),
        fake_provider=FakeLLMProvider(handler=handler),
    )
    out_perm = permissive_no_rag_answer("What is minimum attendance?", client=client)
    assert out_perm["abstained"] is False and "80%" in out_perm["answer"]

    out_doc = single_full_doc_answer("What is minimum attendance?", "mca_pg_regulations.md", "R.8.3 Minimum attendance is 75%.", client=client)
    assert out_doc["abstained"] is False and "75%" in out_doc["answer"]


def test_fair_baseline_runners_and_summary(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    golden = load_golden("data/golden.jsonl")[:3] + [g for g in load_golden("data/golden.jsonl") if not g["answerable"]][:2]

    def handler(system, user, model, max_tokens):
        if "<full_document>" in user:
            if "parking" in user.lower() or "cafeteria" in user.lower() or "curfew" in user.lower() or "hostel" in user.lower():
                return "I don't know."
            return "Ordinance specifies 180 minutes / two weeks / examination rules."
        # Permissive general knowledge guesses incorrectly on everything
        return "SRMIST usually sets this to 60 days or 75% across programmes."

    client = LLMClient(
        provider="fake",
        model="fake-v1",
        cache_dir=str(tmp_path / "cache"),
        usage_path=str(tmp_path / "usage.jsonl"),
        fake_provider=FakeLLMProvider(handler=handler),
    )
    perm = run_norag_permissive_stage(golden, client=client, checkpoint_path=str(tmp_path / "perm.jsonl"))
    full = run_single_full_doc_stage(golden, client=client, checkpoint_path=str(tmp_path / "full.jsonl"), docs_dir="data/docs")

    assert perm["completed_questions"] == len(golden)
    assert full["completed_questions"] == len(golden)
    assert perm["metrics"]["errors"] == 0
    assert full["metrics"]["errors"] == 0
    assert full["metrics"]["answer_acc"] > 0.0
    assert "fabrication_rate" in perm["metrics"]
    assert "refusal_rate" in perm["metrics"]
    assert perm["metrics"]["fabrication_rate"] > 0.0

    rep = summarize_fair_baselines(perm, full, strict_norag_res=perm, hybrid_llm_res=full, out_dir=str(tmp_path))
    assert (tmp_path / "fair_baselines.json").exists()
    assert (tmp_path / "fair_baselines.md").exists()
    assert len(rep["baselines"]) >= 2
