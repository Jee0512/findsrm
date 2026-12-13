"""Tests for Part 1 Item 4: Error Analysis v2 grouping and 5 representative failure examples."""
import json

from src.error_analysis_v2 import build_error_analysis_v2


def test_build_error_analysis_v2_on_real_results(tmp_path):
    rep = build_error_analysis_v2(
        results_path="results/results.json",
        llm_rag_path="results/llm_rag_results.json",
        full_doc_path="results/llm_single_full_doc.json",
        permissive_path="results/llm_norag_permissive.json",
        out_dir=str(tmp_path),
    )
    assert "systems" in rep
    assert "offline_final" in rep["systems"]
    assert "llm_rag_hybrid" in rep["systems"]
    assert "single_full_doc" in rep["systems"]
    assert "permissive_norag" in rep["systems"]

    examples = rep["representative_examples"]
    assert len(examples) == 5
    for ex in examples:
        assert ex["question"]
        assert ex["system"]
        assert ex["root_cause"]
        assert ex["lesson"]
        assert "model_output" in ex
        assert "expected_evidence" in ex

    assert (tmp_path / "error_analysis_v2.json").exists()
    assert (tmp_path / "error_analysis_v2.md").exists()
    saved = json.loads((tmp_path / "error_analysis_v2.json").read_text(encoding="utf-8"))
    assert len(saved["representative_examples"]) == 5
