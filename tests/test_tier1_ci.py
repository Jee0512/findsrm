"""Tier 1 Item 7 tests: synthetic CI evaluation, metric-regression gate, and results schema validation."""
import json

from scripts.ci_check import check_metric_regression, run_synthetic_ci_eval, validate_committed_results


def test_synthetic_fixture_eval_passes_regression_gate():
    metrics, report = run_synthetic_ci_eval(
        docs_dir="tests/fixtures/synthetic_docs",
        golden_path="tests/fixtures/synthetic_golden.jsonl",
        thresholds_path="tests/fixtures/baseline_thresholds.json",
    )
    assert metrics["recall_at_k"] >= 0.85
    assert metrics["answer_acc"] >= 0.80
    assert report["passed"] is True, f"Synthetic CI gate failed: {report}"


def test_metric_regression_gate_fails_on_drop():
    thresholds = {
        "margin": 0.05,
        "baselines": {"recall_at_k": 0.90, "answer_acc": 0.85, "citation_acc": 0.85, "abstain_acc": 0.85},
        "max_hallucination": 0.15,
    }
    bad_metrics = {
        "recall_at_k": 0.70,
        "answer_acc": 0.60,
        "citation_acc": 0.85,
        "abstain_acc": 0.90,
        "hallucination": 0.10,
    }
    rep = check_metric_regression(bad_metrics, thresholds)
    assert rep["passed"] is False
    assert any("recall_at_k" in f for f in rep["failures"])
    assert any("answer_acc" in f for f in rep["failures"])


def test_validate_committed_results_checks_schema_and_catches_corruption(tmp_path):
    ok_res = validate_committed_results("results/results.json", "results/results.md")
    assert ok_res["passed"] is True, f"Committed results validation failed: {ok_res}"

    bad_json = tmp_path / "results.json"
    bad_md = tmp_path / "results.md"
    bad_json.write_text(json.dumps({"experiments": []}), encoding="utf-8")
    bad_md.write_text("", encoding="utf-8")
    bad_res = validate_committed_results(str(bad_json), str(bad_md))
    assert bad_res["passed"] is False
    assert len(bad_res["errors"]) >= 2

    missing_res = validate_committed_results(str(tmp_path / "nope.json"), str(tmp_path / "nope.md"))
    assert missing_res["passed"] is False


def test_ci_workflow_and_requirements_are_lightweight_and_secret_free():
    import os

    assert os.path.isfile("requirements-ci.txt")
    req_lines = [
        ln.strip().lower()
        for ln in open("requirements-ci.txt", encoding="utf-8")
        if ln.strip() and not ln.strip().startswith("#")
    ]
    req_ci = "\n".join(req_lines)
    assert "torch" not in req_ci
    assert "sentence-transformers" not in req_ci
    assert "httpx" in req_ci

    wf_path = ".github/workflows/ci.yml"
    assert os.path.isfile(wf_path)
    wf = open(wf_path, encoding="utf-8").read()
    for token in ("RAG_OFFLINE", "CI_SKIP_NEURAL", "pytest", "scripts/ci_check.py", "requirements-ci.txt"):
        assert token in wf
    assert "ANTHROPIC_API_KEY" not in wf
    assert "GEMINI_API_KEY" not in wf


def test_readme_has_ci_badge_and_coverage_section():
    import os

    assert os.path.isfile("README.md")
    readme = open("README.md", encoding="utf-8").read()
    assert "Jee0512/findsrm/actions/workflows/ci.yml" in readme
    assert "What CI Covers" in readme
    assert "What CI Cannot Cover" in readme
    assert "NOT YET RUN" in readme
