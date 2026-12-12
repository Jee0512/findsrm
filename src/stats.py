"""Statistical honesty helpers: bootstrap 95% CIs, paired bootstrap tests, and confidence calibration."""
import numpy as np


def bootstrap_ci(values, n_resamples=2000, ci=0.95, seed=0):
    """Return {'mean', 'low', 'high', 'n'} via seeded percentile bootstrap."""
    arr = np.asarray([float(v) for v in values if v is not None], dtype=float)
    n = len(arr)
    if n == 0:
        return {"mean": 0.0, "low": 0.0, "high": 0.0, "n": 0}
    mean = float(arr.mean())
    if np.all(arr == arr[0]) or n == 1:
        return {"mean": round(mean, 4), "low": round(mean, 4), "high": round(mean, 4), "n": n}

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_resamples, n))
    boot_means = arr[idx].mean(axis=1)
    alpha = (1.0 - ci) / 2.0
    low, high = np.quantile(boot_means, [alpha, 1.0 - alpha])
    return {
        "mean": round(mean, 4),
        "low": round(float(low), 4),
        "high": round(float(high), 4),
        "n": n,
    }


def paired_bootstrap_test(vals_a, vals_b, n_resamples=2000, ci=0.95, seed=0):
    """Compare two systems paired on the same questions using seeded bootstrap on diffs (B - A)."""
    pairs = [(float(a), float(b)) for a, b in zip(vals_a, vals_b) if a is not None and b is not None]
    n = len(pairs)
    if n == 0:
        return {
            "n_pairs": 0,
            "mean_a": 0.0,
            "mean_b": 0.0,
            "delta": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "p_value": 1.0,
            "significant": False,
            "note": "No paired observations available.",
        }

    arr_a = np.asarray([p[0] for p in pairs], dtype=float)
    arr_b = np.asarray([p[1] for p in pairs], dtype=float)
    diffs = arr_b - arr_a
    delta = float(diffs.mean())

    if np.all(diffs == 0.0):
        return {
            "n_pairs": n,
            "mean_a": round(float(arr_a.mean()), 4),
            "mean_b": round(float(arr_b.mean()), 4),
            "delta": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "p_value": 1.0,
            "significant": False,
            "note": f"Identical scores across all n={n} paired questions; not significant.",
        }

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_resamples, n))
    boot_diffs = diffs[idx].mean(axis=1)
    alpha = (1.0 - ci) / 2.0
    ci_low, ci_high = [float(x) for x in np.quantile(boot_diffs, [alpha, 1.0 - alpha])]

    # Two-sided bootstrap p-value: fraction of bootstrap resamples crossing zero (with +1 smoothing)
    if delta >= 0:
        p_tail = float(np.mean(boot_diffs <= 0.0))
    else:
        p_tail = float(np.mean(boot_diffs >= 0.0))
    p_value = min(1.0, max(1.0 / n_resamples, 2.0 * p_tail))

    significant = bool(ci_low > 0.0 or ci_high < 0.0)
    if significant:
        note = f"Significant at 95% CI (n={n} paired questions; CI excludes 0)."
    elif n < 30:
        note = f"Not significant (95% CI includes 0; small sample n={n} has limited statistical power)."
    else:
        note = f"Not significant (95% CI includes 0 over n={n} paired questions)."

    return {
        "n_pairs": n,
        "mean_a": round(float(arr_a.mean()), 4),
        "mean_b": round(float(arr_b.mean()), 4),
        "delta": round(delta, 4),
        "ci_low": round(ci_low, 4),
        "ci_high": round(ci_high, 4),
        "p_value": round(p_value, 4),
        "significant": significant,
        "note": note,
    }


def extract_metric_series(per_question, metric):
    """Extract aligned per-question observation series for a named evaluation metric."""
    if metric == "recall_at_k":
        return [int(r["recall_hit"]) for r in per_question if r.get("answerable")]
    if metric == "mrr":
        return [float(r["reciprocal_rank"]) for r in per_question if r.get("answerable")]
    if metric == "answer_acc":
        return [int(r["answer_ok"]) for r in per_question if r.get("answerable")]
    if metric == "citation_acc":
        return [int(r["citation_ok"]) for r in per_question if r.get("answerable")]
    if metric == "faithfulness":
        return [float(r["faithfulness"]) for r in per_question if r.get("answerable")]
    if metric == "abstain_acc":
        return [int(r["abstained"]) for r in per_question if not r.get("answerable")]
    if metric == "hallucination":
        return [int(not r["abstained"]) for r in per_question if not r.get("answerable")]
    if metric == "overall_pass":
        return [int(r["passed"]) for r in per_question]
    raise ValueError(f"Unknown metric for series extraction: {metric!r}")


def compute_experiment_cis(per_question, n_resamples=2000, seed=0):
    """Compute bootstrap 95% CIs for every core evaluation metric from per_question logs."""
    out = {}
    for idx, metric in enumerate(
        ("recall_at_k", "mrr", "answer_acc", "citation_acc", "faithfulness", "abstain_acc", "hallucination", "overall_pass")
    ):
        series = extract_metric_series(per_question, metric)
        out[metric] = bootstrap_ci(series, n_resamples=n_resamples, seed=seed + idx)
    return out


def format_ci(ci_dict, digits=2):
    """Format {'mean', 'low', 'high'} cleanly as '0.90 [0.83, 0.96]'."""
    return f"{ci_dict['mean']:.{digits}f} [{ci_dict['low']:.{digits}f}, {ci_dict['high']:.{digits}f}]"


def calibrate_confidence(top_cov: float, top_rerank: float, has_conflict: bool = False, abstained: bool = False) -> dict:
    """Map retrieval coverage & rerank score to calibrated High / Medium / Low confidence."""
    score = round(0.65 * float(top_cov) + 0.35 * float(top_rerank), 4)
    if abstained or top_cov < 0.50 or top_rerank < 0.20:
        level = "Low"
        reason = f"Low retrieval support (coverage={top_cov:.2f}, rerank={top_rerank:.2f}); below operating threshold."
    elif top_cov >= 0.70 and top_rerank >= 0.35:
        if has_conflict:
            level = "Medium"
            reason = f"High coverage ({top_cov:.2f}), capped at Medium because retrieved sources disagree."
        else:
            level = "High"
            reason = f"High query coverage ({top_cov:.2f}) & rerank ({top_rerank:.2f}); low-hallucination regime (>=0.70)."
    else:
        level = "Medium"
        reason = (
            f"Moderate support (coverage={top_cov:.2f}, rerank={top_rerank:.2f}; ~20% unanswerable hallucination regime)."
        )
    return {
        "level": level,
        "score": score,
        "coverage": round(float(top_cov), 4),
        "rerank": round(float(top_rerank), 4),
        "reason": reason,
    }
