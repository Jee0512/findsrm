"""Tests for live/dry-run LLM evaluation runner, caching, resume, error analysis, and hand-score template."""
import csv
import json
import os

from src.eval_llm import (
    classify_llm_error,
    create_hand_scores_template,
    estimate_full_run,
    run_judge_stage,
    run_norag_stage,
    run_rag_llm_stage,
)
from src.evaluate import load_golden
from src.llm import FakeLLMProvider, LLMClient


def test_dry_run_estimate_counts_calls_and_never_calls_provider(tmp_path):
    golden = load_golden("data/golden.jsonl")[:10]
    called = {"n": 0}

    def fail_if_called(s, u, m, t):
        called["n"] += 1
        return "should not run"

    client = LLMClient(
        provider="gemini",
        model="gemini-3.5-flash-lite",
        dry_run=True,
        usage_path=str(tmp_path / "dry_usage.jsonl"),
        fake_provider=FakeLLMProvider(handler=fail_if_called),
    )
    est = estimate_full_run(golden, client=client, docs_dir="data/docs", include_neural=False)
    assert called["n"] == 0
    assert est["stages"]["rag_llm"]["calls"] <= len(golden)
    assert est["stages"]["norag"]["calls"] == len(golden)
    assert est["stages"]["judge"]["calls"] == len(golden)
    assert est["total_calls"] > 0
    assert est["total_est_tokens"] > 0


def test_rag_norag_judge_resume_and_checkpoint(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    golden = load_golden("data/golden.jsonl")[:4] + [g for g in load_golden("data/golden.jsonl") if not g["answerable"]][:2]

    calls = {"n": 0}

    def flaky_then_ok(system, user, model, max_tokens):
        calls["n"] += 1
        if "strict JSON" in system or "faithfulness rubric" in system.lower():
            return '{"faithfulness": 5, "relevance": 5, "rationale": "Grounded in cited chunk."}'
        if "general knowledge only" in system.lower():
            return "I don't know."
        if calls["n"] == 2:
            raise RuntimeError("Simulated interruption on question 2")
        return "Verified answer [1]."

    cache_dir = str(tmp_path / "cache")
    ckpt_rag = str(tmp_path / "rag_ckpt.jsonl")
    c_fail = LLMClient(
        provider="fake",
        model="fake-v1",
        max_retries=0,
        cache_dir=cache_dir,
        usage_path=str(tmp_path / "u.jsonl"),
        fake_provider=FakeLLMProvider(handler=flaky_then_ok),
    )

    try:
        run_rag_llm_stage(golden, client=c_fail, checkpoint_path=ckpt_rag, docs_dir="data/docs")
    except RuntimeError:
        pass

    assert os.path.isfile(ckpt_rag)
    done_before = len([ln for ln in open(ckpt_rag, encoding="utf-8") if ln.strip()])
    assert done_before == 1

    # Resume using a fresh client pointing to the same checkpoint + cache
    resumed_calls = {"n": 0}

    def ok_handler(system, user, model, max_tokens):
        resumed_calls["n"] += 1
        if "strict json" in system.lower():
            return '{"faithfulness": 5, "relevance": 4, "rationale": "Direct match."}'
        if "general knowledge only" in system.lower():
            return "I don't know."
        return "Verified answer [1]."

    c_ok = LLMClient(
        provider="fake",
        model="fake-v1",
        max_retries=0,
        cache_dir=cache_dir,
        usage_path=str(tmp_path / "u.jsonl"),
        fake_provider=FakeLLMProvider(handler=ok_handler),
    )
    rag_res = run_rag_llm_stage(golden, client=c_ok, checkpoint_path=ckpt_rag, docs_dir="data/docs")
    assert len(rag_res["rows"]) == len(golden)
    # Question 1 was resumed from checkpoint, so ok_handler was called fewer than len(golden) times
    assert resumed_calls["n"] < len(golden)

    norag_res = run_norag_stage(golden, client=c_ok, checkpoint_path=str(tmp_path / "norag_ckpt.jsonl"))
    assert len(norag_res["rows"]) == len(golden)

    judge_res = run_judge_stage(rag_res["rows"], client=c_ok, checkpoint_path=str(tmp_path / "judge_ckpt.jsonl"))
    assert len(judge_res["rows"]) == len(golden)
    assert judge_res["agreement_status"] == "NOT YET VALIDATED"
    assert all(r["rationale"] for r in judge_res["rows"])

    tpl_path = tmp_path / "hand_scores_template.csv"
    create_hand_scores_template(rag_res["rows"], out_path=str(tpl_path), sample_size=4, seed=42)
    with open(tpl_path, encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == 4
    assert all(r["human_faithfulness_1_to_5"] == "" and r["human_relevance_1_to_5"] == "" for r in csv_rows)


def test_classify_llm_error_categories():
    assert classify_llm_error({"answerable": True, "abstained": True, "recall_hit": True}) == "wrong refusal"
    assert classify_llm_error({"answerable": True, "abstained": False, "recall_hit": False}) == "bad retrieval"
    assert classify_llm_error({"answerable": True, "abstained": False, "recall_hit": True, "answer_ok": False}) == "model ignored context"
    assert classify_llm_error({"answerable": False, "abstained": False}) == "answered out of scope"
