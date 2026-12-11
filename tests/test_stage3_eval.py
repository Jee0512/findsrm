"""Stage 3 pytest suite: golden drafting from official docs only, validator checks, and eval metrics."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.evaluate import load_golden, run
from src.make_golden import draft_candidates, validate_golden
from src.pipeline import DEFAULT


def test_draft_excludes_samples_and_meets_targets(tmp_path):
    out_jsonl = tmp_path / "draft.jsonl"
    out_md = tmp_path / "review.md"
    drafts = draft_candidates("data/docs", out_path=str(out_jsonl), review_path=str(out_md), use_llm=False)

    assert len(drafts) >= 60
    sample_names = set(os.listdir("data/sample_docs"))
    assert all(r.get("doc") not in sample_names for r in drafts)
    assert out_md.exists() and "Expected Answer (Draft)" in out_md.read_text(encoding="utf-8")

    summary = validate_golden(str(out_jsonl), docs_dir="data/docs")
    assert summary["errors"] == []
    assert summary["total"] >= 60
    assert summary["unanswerable"] >= 15
    assert summary["multi_fact"] >= 10


def test_golden_draft_file_is_valid():
    summary = validate_golden("data/golden_draft.jsonl", docs_dir="data/docs")
    assert summary["errors"] == []
    assert summary["total"] >= 60
    assert summary["unanswerable"] == 15
    assert summary["multi_fact"] >= 10


def test_validator_catches_duplicates_leaks_and_missing_evidence(tmp_path):
    bad_jsonl = tmp_path / "bad.jsonl"
    rows = [
        {
            "question": "What is the minimum attendance?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "at least 75% in all courses",
            "facts": ["75%"],
            "category": "numeric",
        },
        # Duplicate question
        {
            "question": "What is the minimum attendance?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "at least 75% in all courses",
            "facts": ["75%"],
            "category": "numeric",
        },
        # Leaked answer fact (80)
        {
            "question": "Does MCA require 80 credits?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 11,
            "evidence": "minimum of 80 credits",
            "facts": ["80"],
            "category": "numeric",
        },
        # Missing evidence
        {
            "question": "What is the invented rule?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 1,
            "evidence": "this phrase definitely does not exist anywhere in the pdf",
            "facts": ["invented"],
            "category": "single-fact",
        },
    ]
    bad_jsonl.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    summary = validate_golden(str(bad_jsonl), docs_dir="data/docs")
    joined = "\n".join(summary["errors"])
    assert "duplicate question" in joined
    assert "leaked in question" in joined
    assert "not found in mca_pg_regulations.md" in joined


def test_evaluate_returns_all_metrics_and_per_question():
    golden = load_golden("data/golden_draft.jsonl")[:20]
    # Ensure at least one answerable and one unanswerable in slice
    subset = golden[:5] + [g for g in load_golden("data/golden_draft.jsonl") if not g["answerable"]][:3]
    metrics, failures, per_q = run(DEFAULT, subset, include_samples=False)

    for key in (
        "recall_at_k",
        "mrr",
        "answer_acc",
        "citation_acc",
        "faithfulness",
        "abstain_acc",
        "hallucination",
        "ms_per_q",
        "p50_ms",
        "p95_ms",
        "tokens",
        "cost_usd",
    ):
        assert key in metrics
    assert len(per_q) == len(subset)
    assert isinstance(failures, list)
