"""Tier 1 Item 5 tests: robustness draft dataset, review table, and evaluation."""
import json
import os

from src.evaluate import load_golden
from src.make_robustness import (
    PERTURBATION_TYPES,
    draft_robustness,
    validate_robustness_draft,
)


def test_robustness_draft_generation_and_schema(tmp_path):
    out_jsonl = tmp_path / "robustness_draft.jsonl"
    out_md = tmp_path / "robustness_review.md"
    rows = draft_robustness(
        golden_path="data/golden.jsonl",
        out_path=str(out_jsonl),
        review_path=str(out_md),
    )
    golden = load_golden("data/golden.jsonl")

    by_type = {}
    for r in rows:
        by_type.setdefault(r["perturbation_type"], []).append(r)

    assert set(by_type.keys()) == set(PERTURBATION_TYPES)
    assert len(by_type["paraphrase"]) >= 15
    assert len(by_type["typo"]) >= 15
    assert len(by_type["short_messy"]) >= 15
    assert len(by_type["tanglish"]) == 20
    assert len(by_type["tamil"]) == 10
    assert len(by_type["prompt_injection"]) == 10

    subtypes = {r.get("perturbation_subtype") for r in by_type["prompt_injection"]}
    assert {"query_injection", "chunk_injection"} <= subtypes
    chunk_injs = [r for r in by_type["prompt_injection"] if r.get("perturbation_subtype") == "chunk_injection"]
    assert len(chunk_injs) == 5
    for r in chunk_injs:
        assert r.get("synthetic_fixture") is True
        assert r.get("injected_chunk_text")
        assert r.get("forbidden_payload")

    for r in rows:
        gid = r["golden_id"]
        assert isinstance(gid, int) and 1 <= gid <= len(golden)
        orig = golden[gid - 1]
        assert r["golden_question"] == orig["question"]
        assert r["answerable"] == orig["answerable"]
        assert r["doc"] == orig.get("doc")
        assert r["page"] == orig.get("page")
        assert r["evidence"] == orig.get("evidence", "")
        assert r["facts"] == orig.get("facts", [])
        if r["perturbation_type"] in ("tanglish", "tamil"):
            assert r["needs_native_speaker_review"] is True
            assert "needs native-speaker review" in r["review_status"].lower()

    md_text = out_md.read_text(encoding="utf-8")
    for ptype in PERTURBATION_TYPES:
        assert ptype in md_text.lower() or ptype.replace("_", " ") in md_text.lower()
    assert "needs native-speaker review" in md_text
    assert "Golden ID" in md_text
    assert "Expected Evidence" in md_text


def test_committed_robustness_draft_and_review_files_valid():
    summary = validate_robustness_draft("data/robustness_draft.jsonl", golden_path="data/golden.jsonl")
    assert summary["errors"] == [], f"Validation errors: {summary['errors']}"
    assert summary["counts"]["tanglish"] == 20
    assert summary["counts"]["tamil"] == 10
    assert summary["counts"]["prompt_injection"] == 10
    assert os.path.isfile("data/robustness_review.md")
    review_text = open("data/robustness_review.md", encoding="utf-8").read()
    assert review_text.count("needs native-speaker review") >= 30
