"""Offline CI check script for FindSRM.

1. Evaluates the offline RAG pipeline against the synthetic fixture corpus and
   golden set under tests/fixtures/, enforcing a metric-regression gate.
2. Validates committed local evaluation outputs (results/results.json and
   results/results.md) so missing or corrupted metrics fail the build.

Never downloads models, calls external APIs, or touches copyrighted raw PDFs.
"""
import argparse
import json
import os
import sys

os.environ.setdefault("RAG_OFFLINE", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.evaluate import load_golden, run as eval_run
from src.pipeline import DEFAULT


def check_metric_regression(metrics: dict, thresholds: dict) -> dict:
    """Fail if any core metric drops below baseline - margin (or hallucination exceeds ceiling + margin)."""
    margin = float(thresholds.get("margin", 0.05))
    baselines = thresholds.get("baselines", {})
    failures = []

    for metric, baseline in baselines.items():
        val = float(metrics.get(metric, 0.0))
        floor = float(baseline) - margin
        if val < floor:
            failures.append(f"{metric}={val:.4f} dropped below floor {floor:.4f} (baseline {baseline:.2f} - margin {margin:.2f})")

    if "max_hallucination" in thresholds:
        halluc = float(metrics.get("hallucination", 1.0))
        ceil = float(thresholds["max_hallucination"]) + margin
        if halluc > ceil:
            failures.append(
                f"hallucination={halluc:.4f} exceeded ceiling {ceil:.4f} (max {thresholds['max_hallucination']:.2f} + margin {margin:.2f})"
            )

    return {"passed": len(failures) == 0, "failures": failures, "margin": margin}


def run_synthetic_ci_eval(
    docs_dir="tests/fixtures/synthetic_docs",
    golden_path="tests/fixtures/synthetic_golden.jsonl",
    thresholds_path="tests/fixtures/baseline_thresholds.json",
):
    """Run offline evaluation on the synthetic fixture set and check regression thresholds."""
    golden = load_golden(golden_path)
    with open(thresholds_path, encoding="utf-8") as f:
        thresholds = json.load(f)

    metrics, failures, _ = eval_run({**DEFAULT, "docs_dir": docs_dir}, golden, include_samples=False)
    gate = check_metric_regression(metrics, thresholds)
    gate["synthetic_failures"] = failures
    gate["num_questions"] = len(golden)
    return metrics, gate


def validate_committed_results(results_json_path="results/results.json", results_md_path="results/results.md") -> dict:
    """Ensure committed local evaluation artifacts exist, are valid JSON/Markdown, and have numeric metrics."""
    errors = []

    if not os.path.isfile(results_json_path):
        errors.append(f"Missing {results_json_path}")
    else:
        try:
            with open(results_json_path, encoding="utf-8") as f:
                data = json.load(f)
            for req_key in ("updated_at", "golden_counts", "experiments", "experiment_cis", "paired_comparisons"):
                if req_key not in data:
                    errors.append(f"{results_json_path} missing key: {req_key}")
            exps = data.get("experiments") or []
            if not isinstance(exps, list) or len(exps) == 0:
                errors.append(f"{results_json_path} has no experiments")
            else:
                for row in exps:
                    if not isinstance(row, list) or len(row) != 2 or not isinstance(row[1], dict):
                        errors.append(f"{results_json_path} malformed experiment row: {row!r}")
                        break
                    for m_name in ("recall_at_k", "mrr", "answer_acc", "citation_acc", "abstain_acc", "hallucination"):
                        val = row[1].get(m_name)
                        if not isinstance(val, (int, float)) or not (0.0 <= float(val) <= 1.0):
                            errors.append(f"{results_json_path} invalid metric {m_name}={val!r}")
                            break
            gc = data.get("golden_counts") or {}
            if not (isinstance(gc.get("total"), int) and gc["total"] > 0 and isinstance(gc.get("answerable"), int)):
                errors.append(f"{results_json_path} invalid golden_counts: {gc!r}")
        except Exception as exc:
            errors.append(f"Failed parsing {results_json_path}: {exc}")

    if not os.path.isfile(results_md_path):
        errors.append(f"Missing {results_md_path}")
    else:
        with open(results_md_path, encoding="utf-8") as f:
            md_text = f.read().strip()
        if not md_text or "| experiment |" not in md_text:
            errors.append(f"{results_md_path} is empty or missing results table")

    return {"passed": len(errors) == 0, "errors": errors}


def main():
    ap = argparse.ArgumentParser(description="Run offline synthetic CI evaluation + committed results validation.")
    ap.add_argument("--docs-dir", default="tests/fixtures/synthetic_docs")
    ap.add_argument("--golden", default="tests/fixtures/synthetic_golden.jsonl")
    ap.add_argument("--thresholds", default="tests/fixtures/baseline_thresholds.json")
    ap.add_argument("--results-json", default="results/results.json")
    ap.add_argument("--results-md", default="results/results.md")
    args = ap.parse_args()

    metrics, gate = run_synthetic_ci_eval(args.docs_dir, args.golden, args.thresholds)
    res_check = validate_committed_results(args.results_json, args.results_md)

    print("=== Synthetic Fixture Offline Evaluation (CI) ===")
    for k in ("recall_at_k", "mrr", "answer_acc", "citation_acc", "abstain_acc", "hallucination"):
        print(f"  {k}: {metrics[k]:.4f}")
    print(f"Regression Gate: {'PASS' if gate['passed'] else 'FAIL'}")
    for err in gate["failures"]:
        print(f"  [FAIL] {err}")

    print("=== Committed Local Results Validation ===")
    print(f"Results Check: {'PASS' if res_check['passed'] else 'FAIL'}")
    for err in res_check["errors"]:
        print(f"  [FAIL] {err}")

    if not gate["passed"] or not res_check["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
