"""Tier 1 Item 6 tests: bootstrap 95% CIs, paired significance testing, and confidence calibration."""
from src.stats import (
    bootstrap_ci,
    calibrate_confidence,
    compute_experiment_cis,
    paired_bootstrap_test,
)


def test_bootstrap_ci_bounds_and_edge_cases():
    empty = bootstrap_ci([])
    assert empty == {"mean": 0.0, "low": 0.0, "high": 0.0, "n": 0}

    const = bootstrap_ci([1.0] * 20, seed=0)
    assert const["mean"] == 1.0 and const["low"] == 1.0 and const["high"] == 1.0

    vals = [1] * 14 + [0] * 6
    ci = bootstrap_ci(vals, n_resamples=1000, seed=42)
    assert ci["n"] == 20
    assert abs(ci["mean"] - 0.70) < 1e-6
    assert 0.0 <= ci["low"] < ci["mean"] < ci["high"] <= 1.0


def test_paired_bootstrap_detects_significant_and_nonsignificant_diffs():
    # Clearly significant improvement on 70 paired questions
    a_bad = [0] * 40 + [1] * 30
    b_good = [1] * 65 + [0] * 5
    sig = paired_bootstrap_test(a_bad, b_good, n_resamples=1000, seed=0)
    assert sig["significant"] is True
    assert sig["delta"] > 0.3
    assert sig["ci_low"] > 0.0
    assert sig["p_value"] < 0.05

    # Small noisy difference on n=15 unanswerable questions -> NOT significant
    u_a = [1] * 12 + [0] * 3
    u_b = [1] * 13 + [0] * 2
    ns = paired_bootstrap_test(u_a, u_b, n_resamples=1000, seed=0)
    assert ns["significant"] is False
    assert ns["ci_low"] <= 0.0 <= ns["ci_high"]
    assert ns["n_pairs"] == 15
    assert "small" in ns["note"].lower() or "not significant" in ns["note"].lower()


def test_compute_experiment_cis_covers_all_metrics():
    per_q = [
        {
            "answerable": True,
            "recall_hit": True,
            "reciprocal_rank": 1.0,
            "answer_ok": True,
            "citation_ok": True,
            "faithfulness": 1.0,
            "abstained": False,
            "passed": True,
        },
        {
            "answerable": True,
            "recall_hit": False,
            "reciprocal_rank": 0.0,
            "answer_ok": False,
            "citation_ok": False,
            "faithfulness": 0.0,
            "abstained": True,
            "passed": False,
        },
        {
            "answerable": False,
            "recall_hit": None,
            "reciprocal_rank": None,
            "answer_ok": True,
            "citation_ok": None,
            "faithfulness": None,
            "abstained": True,
            "passed": True,
        },
    ]
    cis = compute_experiment_cis(per_q, n_resamples=500, seed=0)
    for k in ("recall_at_k", "mrr", "answer_acc", "citation_acc", "faithfulness", "abstain_acc", "hallucination"):
        assert k in cis
        assert cis[k]["low"] <= cis[k]["mean"] <= cis[k]["high"]


def test_calibrate_confidence_levels():
    high = calibrate_confidence(top_cov=0.82, top_rerank=0.52, has_conflict=False, abstained=False)
    assert high["level"] == "High"

    med = calibrate_confidence(top_cov=0.55, top_rerank=0.25, has_conflict=False, abstained=False)
    assert med["level"] == "Medium"

    # Conflict caps confidence from High down to Medium so user inspects both versions
    conflicted = calibrate_confidence(top_cov=0.85, top_rerank=0.60, has_conflict=True, abstained=False)
    assert conflicted["level"] == "Medium"

    low = calibrate_confidence(top_cov=0.35, top_rerank=0.10, has_conflict=False, abstained=True)
    assert low["level"] == "Low"
