"""Stage 4 pytest suite: multi-seed ablation, SVG/Chart.js figure export, and 5-category failure classification."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ablation import export_figures, run_ablation
from src.chunking import Chunk
from src.evaluate import load_golden
from src.failure_report import classify_failure
from src.pipeline import rewrite_query


def test_ablation_multiseed_and_figures(tmp_path):
    golden = load_golden("data/golden.jsonl")
    subset = golden[:4] + [g for g in golden if not g["answerable"]][:2]
    factors = [
        ("chunking_strategy", "Chunking Strategy", [("fixed", dict(chunking="fixed")), ("paragraph", dict(chunking="paragraph"))]),
        ("retriever", "Retriever", [("bm25", dict(retriever="bm25")), ("hybrid", dict(retriever="hybrid"))]),
    ]
    res = run_ablation(subset, seeds=(0, 1), factors=factors)
    assert len(res) == 2
    assert res[1]["rows"][0]["num_seeds"] == 1  # bm25 deterministic
    assert res[1]["rows"][1]["num_seeds"] == 2  # hybrid repeated over 2 seeds
    assert "mean" in res[1]["rows"][1]["metrics"]["recall_at_k"]
    assert "std" in res[1]["rows"][1]["metrics"]["recall_at_k"]

    charts = export_figures(res, out_dir=str(tmp_path))
    assert (tmp_path / "charts_data.json").exists()
    assert (tmp_path / "ablation_chunking_strategy.svg").exists()
    assert (tmp_path / "ablation_retriever.svg").exists()
    assert "<svg" in (tmp_path / "ablation_retriever.svg").read_text(encoding="utf-8")
    loaded = json.loads((tmp_path / "charts_data.json").read_text(encoding="utf-8"))
    assert "retriever" in loaded


def test_query_rewrite_expands_acronyms():
    rewritten = rewrite_query("What is the MCA exam CGPA rule?")
    assert "examination" in rewritten.lower()
    assert "master of computer applications" in rewritten.lower()
    assert "cumulative grade point average" in rewritten.lower()


def test_failure_report_five_categories():
    c_match = Chunk(id="mca_pg_regulations.md#17", doc="mca_pg_regulations.md", text="At least 75% attendance is required.")
    c_other = Chunk(id="examination-policy.md#1", doc="examination-policy.md", text="Unrelated examination rule.")
    g_ans = {"question": "Min attendance?", "answerable": True, "doc": "mca_pg_regulations.md", "evidence": "75% attendance", "facts": ["75%"], "category": "numeric"}
    g_un = {"question": "Shuttle bus route?", "answerable": False, "category": "unanswerable"}

    # 1. retrieval miss (neither top_k nor pool contains evidence)
    f1 = classify_failure(g_ans, {"abstained": False, "answer": "Unrelated", "context": [c_other]}, [c_other], [c_other])
    assert f1["failure_category"] == "retrieval miss"

    # 2. ranking (evidence in pool, not in top_k)
    f2 = classify_failure(g_ans, {"abstained": False, "answer": "Unrelated", "context": [c_other]}, [c_other], [c_other, c_match])
    assert f2["failure_category"] == "ranking"

    # 3. wrong abstain (evidence in top_k, but abstained)
    f3 = classify_failure(g_ans, {"abstained": True, "answer": "I don't know.", "context": [c_match]}, [c_match], [c_match])
    assert f3["failure_category"] == "wrong abstain"

    # 4. generation (evidence in top_k, answered, missing fact 75%)
    f4 = classify_failure(g_ans, {"abstained": False, "answer": "Attendance is mandatory.", "context": [c_match]}, [c_match], [c_match])
    assert f4["failure_category"] == "generation"

    # 5. missed abstain (unanswerable, failed to abstain)
    f5 = classify_failure(g_un, {"abstained": False, "answer": "Route 5.", "context": [c_other]}, [c_other], [c_other])
    assert f5["failure_category"] == "missed abstain"
