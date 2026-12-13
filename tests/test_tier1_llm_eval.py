"""Tests for live/dry-run LLM evaluation runner, caching, resume, error analysis, and hand-score template."""
import csv
import json
import os

from src.eval_llm import (
    build_llm_summary,
    classify_llm_error,
    create_hand_scores_template,
    estimate_full_run,
    run_judge_stage,
    run_neural_variants,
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
    assert judge_res["agreement_status"] == "NOT YET VALIDATED against human scores"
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


def test_rate_limit_stops_cleanly_without_looping_and_summary_builds(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    golden = load_golden("data/golden.jsonl")[:5]
    seen_calls = {"n": 0}

    def hit_429_on_second(system, user, model, max_tokens):
        seen_calls["n"] += 1
        if seen_calls["n"] == 2:
            raise RuntimeError("HTTP 429 from gemini: RESOURCE_EXHAUSTED daily quota reached")
        return "Verified answer [1]."

    ckpt = str(tmp_path / "rag_429.jsonl")
    c429 = LLMClient(
        provider="fake",
        model="gemini-3.5-flash-lite",
        max_retries=0,
        cache_dir=str(tmp_path / "cache"),
        usage_path=str(tmp_path / "u.jsonl"),
        fake_provider=FakeLLMProvider(handler=hit_429_on_second),
    )
    partial = run_rag_llm_stage(golden, client=c429, checkpoint_path=ckpt, docs_dir="data/docs")
    # Must stop immediately on 429 without looping over remaining 3 questions
    assert seen_calls["n"] == 2
    assert partial["stopped_on_rate_limit"] is True
    assert "429" in partial["rate_limit_error"]
    assert len(partial["rows"]) == 1
    assert len([ln for ln in open(ckpt, encoding="utf-8") if ln.strip()]) == 1

    # Summary builder handles partial or full results cleanly
    rag_full = {
        "system": "LLM RAG (Hybrid + heuristic)",
        "provider": "gemini",
        "model": "gemini-3.5-flash-lite",
        "config": {"retriever": "hybrid", "rerank": True},
        "metrics": partial["metrics"],
        "cis": partial["cis"],
        "rows": partial["rows"],
        "calls_used": 1,
        "stopped_on_rate_limit": True,
        "rate_limit_error": partial["rate_limit_error"],
    }
    norag_res = {
        "system": "No-RAG LLM Baseline (no documents)",
        "provider": "gemini",
        "model": "gemini-3.5-flash-lite",
        "metrics": partial["metrics"],
        "cis": partial["cis"],
        "rows": [],
        "calls_used": 0,
    }
    judge_res = {
        "system": "LLM-as-Judge (1-5 faithfulness & relevance)",
        "agreement_status": "NOT YET VALIDATED",
        "agreement_note": "NOT YET VALIDATED",
        "faithfulness_1_to_5": {"mean": 5.0, "low": 5.0, "high": 5.0, "n": 1},
        "relevance_1_to_5": {"mean": 5.0, "low": 5.0, "high": 5.0, "n": 1},
        "tokens": 100,
        "cost_usd": 0.0,
        "rate_limit_hits": 0,
        "errors": 0,
        "rows": [],
        "calls_used": 1,
    }
    summary = build_llm_summary(rag_full, norag_res, judge_res, out_dir=str(tmp_path))
    assert (tmp_path / "llm_eval.json").exists()
    assert (tmp_path / "llm_eval.md").exists()
    assert summary["judge_agreement_status"] == "NOT YET VALIDATED"
    assert summary["llm_run"]["model"] == "gemini-3.5-flash-lite"
    md_text = (tmp_path / "llm_eval.md").read_text(encoding="utf-8")
    assert "NOT YET VALIDATED" in md_text
    assert "LLM run" in md_text


def test_rag_pipeline_respects_rag_offline_zero_string(tmp_path, monkeypatch):
    from src.pipeline import RAG

    monkeypatch.setenv("RAG_OFFLINE", "0")
    called = {"n": 0}

    def handler(system, user, model, max_tokens):
        called["n"] += 1
        return "Minimum attendance is 75% [1]."

    client = LLMClient(
        provider="fake",
        model="fake-v1",
        usage_path=str(tmp_path / "u.jsonl"),
        fake_provider=FakeLLMProvider(handler=handler),
    )
    rag = RAG(docs_dir="data/docs", include_samples=False, llm_client=client)
    out = rag.ask("What is the minimum attendance required to write the end semester exam?", batch="2020")
    assert called["n"] == 1
    assert out["tokens"] > 0


def test_committed_llm_summary_and_ui_wiring():
    from fastapi.testclient import TestClient
    import app.api as api

    assert os.path.isfile("results/llm_eval.json")
    assert os.path.isfile("results/llm_eval.md")
    llm_eval = json.load(open("results/llm_eval.json", encoding="utf-8"))
    assert llm_eval["llm_run"]["model"] == "gemini-3.5-flash-lite"
    assert llm_eval["llm_run"]["total_calls_used"] == 370
    assert llm_eval["judge_agreement_status"] == "NOT YET VALIDATED against human scores"
    judge_file = json.load(open("results/judge_results.json", encoding="utf-8"))
    assert judge_file["agreement_status"] == "NOT YET VALIDATED against human scores"
    assert len(llm_eval.get("paired_comparisons", [])) > 0
    statuses = {r["system"]: r["status"] for r in llm_eval["comparison"]}
    assert statuses["LLM RAG (MiniLM + heuristic)"] == "REAL (measured)"
    assert statuses["LLM RAG (MiniLM + CrossEncoder)"] == "REAL (measured)"

    client = TestClient(api.app)
    ev = client.get("/api/evaluation")
    assert ev.status_code == 200
    evb = ev.json()
    assert evb.get("llm_eval") is not None
    assert evb["llm_eval"]["judge_agreement_status"] == "NOT YET VALIDATED against human scores"
    headline_judge = [r for r in evb["headline"]["rows"] if "Judge" in r["system"]][0]
    assert "NOT YET VALIDATED against human scores" in headline_judge["status"]
    assert len(evb["llm_eval"].get("paired_comparisons", [])) > 0

    js = client.get("/static/app.js").text
    for token in ("llm-eval-section", "NOT YET VALIDATED against human scores", "llm-error-cause-select", "llm-errors-wrap", "llm-paired-table"):
        assert token in js


def test_paired_llm_comparisons_significance_and_neural_variants(tmp_path):
    rows_hybrid = [
        {"index": i, "answerable": i < 30, "abstained": i >= 30, "recall_hit": i < 30, "reciprocal_rank": 1.0 if i < 30 else None, "answer_ok": i < 28 or i >= 30, "citation_ok": i < 28 if i < 30 else None, "faithfulness": 0.9 if i < 30 else None, "passed": i < 28 or i >= 30}
        for i in range(36)
    ]
    rows_minilm = [dict(r) for r in rows_hybrid]
    rows_minilm[0]["answer_ok"] = False
    rows_minilm[0]["passed"] = False
    rows_norag = [
        {"index": i, "answerable": i < 30, "abstained": True if i >= 30 else True, "answer_ok": i >= 30, "passed": i >= 30}
        for i in range(36)
    ]
    base_metrics = {"recall_at_k": 1.0, "mrr": 1.0, "answer_acc": 0.93, "citation_acc": 0.93, "faithfulness": 0.9, "abstain_acc": 1.0, "hallucination": 0.0, "ms_per_q": 100.0, "tokens": 100, "cost_usd": 0.0}
    rag_res = {"system": "LLM RAG (Hybrid + heuristic)", "provider": "gemini", "model": "gemini-3.5-flash-lite", "calls_used": 30, "metrics": base_metrics, "cis": {}, "rows": rows_hybrid}
    norag_res = {"system": "No-RAG LLM Baseline (no documents)", "provider": "gemini", "model": "gemini-3.5-flash-lite", "calls_used": 36, "metrics": {**base_metrics, "recall_at_k": 0.0, "answer_acc": 0.0, "citation_acc": 0.0, "faithfulness": 0.0}, "cis": {}, "rows": rows_norag}
    neural_variants = [
        {"system": "LLM RAG (MiniLM + heuristic)", "provider": "gemini", "model": "gemini-3.5-flash-lite", "calls_used": 30, "metrics": base_metrics, "cis": {}, "rows": rows_minilm},
        {"system": "LLM RAG (MiniLM + CrossEncoder)", "provider": "gemini", "model": "gemini-3.5-flash-lite", "calls_used": 30, "metrics": base_metrics, "cis": {}, "rows": rows_hybrid},
    ]
    summary = build_llm_summary(rag_res, norag_res, None, neural_variants=neural_variants, out_dir=str(tmp_path))
    statuses = {r["system"]: r["status"] for r in summary["comparison"]}
    assert statuses["LLM RAG (MiniLM + heuristic)"] == "REAL (measured)"
    assert statuses["LLM RAG (MiniLM + CrossEncoder)"] == "REAL (measured)"

    pcs = summary["paired_comparisons"]
    assert len(pcs) > 0
    norag_vs_hybrid = [p for p in pcs if p["from"] == "No-RAG LLM Baseline (no documents)" and p["to"] == "LLM RAG (Hybrid + heuristic)" and p["metric"] == "answer_acc"]
    assert norag_vs_hybrid and norag_vs_hybrid[0]["significant"] is True
    hybrid_vs_ce = [p for p in pcs if p["from"] == "LLM RAG (Hybrid + heuristic)" and p["to"] == "LLM RAG (MiniLM + CrossEncoder)" and p["metric"] == "answer_acc"]
    assert hybrid_vs_ce and hybrid_vs_ce[0]["significant"] is False
    assert "Statistical Significance" in (tmp_path / "llm_eval.md").read_text(encoding="utf-8")


def test_run_neural_variants_stops_cleanly_on_429(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_OFFLINE", raising=False)
    golden = load_golden("data/golden.jsonl")[:4]
    calls = {"n": 0}

    def hit_429(system, user, model, max_tokens):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("HTTP 429 from gemini: Quota exceeded (retryDelay: 45s)")
        return "Verified answer [1]."

    c429 = LLMClient(
        provider="fake",
        model="gemini-3.5-flash-lite",
        max_retries=0,
        cache_dir=str(tmp_path / "cache"),
        usage_path=str(tmp_path / "u.jsonl"),
        fake_provider=FakeLLMProvider(handler=hit_429),
    )
    variants, stopped_msg = run_neural_variants(
        golden,
        client=c429,
        variant="all",
        checkpoint_dir=str(tmp_path / "ckpt"),
        out_dir=str(tmp_path / "out"),
        docs_dir="data/docs",
    )
    # Stopped after variant 1 hit 429; must not start variant 2
    assert len(variants) == 1
    assert variants[0]["stopped_on_rate_limit"] is True
    assert stopped_msg is not None and "429" in stopped_msg
    assert (tmp_path / "out" / "llm_rag_minilm_heuristic.json").exists()
    assert not (tmp_path / "out" / "llm_rag_minilm_cross_encoder.json").exists()




