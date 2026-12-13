"""Tier 2 Item 9 tests: table extraction from already-downloaded docs and hand-checkable accuracy."""
import json

from src.table_extract import evaluate_table_extraction, extract_all_tables


def test_extract_all_tables_and_accuracy_on_hand_verified_sample():
    tables = extract_all_tables(docs_dir="data/docs")
    assert "fsh_calendar" in tables and len(tables["fsh_calendar"]) == 4
    assert "mca_cla_weightages" in tables and len(tables["mca_cla_weightages"]) >= 4
    assert "exam_robes" in tables and len(tables["exam_robes"]) >= 6
    assert "exam_malpractices" in tables and len(tables["exam_malpractices"]) >= 10

    eval_res = evaluate_table_extraction(
        docs_dir="data/docs",
        gt_path="tests/fixtures/table_sample_gt.json",
    )
    assert eval_res["total_samples"] == 8
    assert eval_res["total_cells"] == 14
    assert eval_res["row_accuracy"] >= 0.85
    assert eval_res["cell_accuracy"] >= 0.85
    assert set(eval_res["tables_detected"]) >= {"fsh_calendar", "mca_cla_weightages", "exam_robes", "exam_malpractices"}
