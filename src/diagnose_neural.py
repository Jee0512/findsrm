"""Part 1 Item 2: Controlled diagnostic analysis of MiniLM & CrossEncoder underperformance.

Investigates truncation, chunk max_words, doc-title prefixing, reranking pool depth,
query prefixes, and BM25+MiniLM fusion weights on a stratified fixed-seed TUNE split,
then evaluates baselines and tune-selected winners cleanly once on HELD-OUT questions.

Usage:
    python -m src.diagnose_neural
"""
import argparse
from datetime import datetime, timezone
import json
import os
import random

from .evaluate import load_golden, run as eval_run
from .ingest import build_chunks
from .pipeline import DEFAULT
from .retrieval import _get_sentence_transformer
from .stats import compute_experiment_cis, paired_bootstrap_test


def split_golden_stratified(golden, seed=42):
    """Split golden questions into stratified ~50/50 tune and held_out lists."""
    rng = random.Random(seed)
    ans = [g for g in golden if g.get("answerable")]
    unans = [g for g in golden if not g.get("answerable")]
    rng.shuffle(ans)
    rng.shuffle(unans)
    mid_a = len(ans) - len(ans) // 2  # 36 tune, 35 held-out
    mid_u = len(unans) // 2           # 7 tune, 8 held-out
    tune = ans[:mid_a] + unans[:mid_u]
    held_out = ans[mid_a:] + unans[mid_u:]
    return tune, held_out


def inspect_truncation(docs_dir="data/docs", model_name="all-MiniLM-L6-v2"):
    """Measure exact subword token lengths vs MiniLM max_seq_length across paragraph chunks."""
    chunks_raw = build_chunks(docs_dir, "paragraph", include_samples=False)
    chunks_150 = build_chunks(docs_dir, "paragraph", include_samples=False, max_words=150, include_prefix=False)
    model = _get_sentence_transformer(model_name)
    tok = model.tokenizer
    max_seq = int(getattr(model, "max_seq_length", 256))

    lens_raw = [len(tok.encode(c.text, truncation=False)) for c in chunks_raw]
    lens_150 = [len(tok.encode(c.text, truncation=False)) for c in chunks_150]
    return {
        "model_name": model_name,
        "max_seq_length": max_seq,
        "unsplit_chunks": len(chunks_raw),
        "unsplit_truncated_count": sum(1 for x in lens_raw if x > max_seq),
        "unsplit_truncated_pct": round(100.0 * sum(1 for x in lens_raw if x > max_seq) / len(lens_raw), 1),
        "unsplit_max_tokens": max(lens_raw),
        "capped150_chunks": len(chunks_150),
        "capped150_truncated_count": sum(1 for x in lens_150 if x > max_seq),
        "capped150_truncated_pct": round(100.0 * sum(1 for x in lens_150 if x > max_seq) / len(lens_150), 1),
        "capped150_max_tokens": max(lens_150),
    }


def _eval_cfg(name, cfg_overrides, subset):
    cfg = {**DEFAULT, **cfg_overrides}
    m, _, per_q = eval_run(cfg, subset, include_samples=False)
    cis = compute_experiment_cis(per_q)
    return {
        "name": name,
        "config": cfg_overrides,
        "metrics": {k: round(float(v), 4) if isinstance(v, (int, float)) else v for k, v in m.items()},
        "cis": cis,
        "per_question": per_q,
    }


def run_diagnostic(golden_path="data/golden.jsonl", docs_dir="data/docs", seed=42, out_dir="results"):
    golden = load_golden(golden_path)
    tune, held_out = split_golden_stratified(golden, seed=seed)
    trunc = inspect_truncation(docs_dir=docs_dir)

    tune_configs = [
        ("baseline: MiniLM + heuristic (unsplit)", dict(retriever="minilm", rerank=True)),
        ("baseline: MiniLM + CrossEncoder (unsplit)", dict(retriever="minilm", rerank="cross_encoder")),
        ("truncation_fix: max_words=150 + keep_prefix", dict(retriever="minilm", max_words=150, include_prefix=True, rerank=True)),
        ("truncation_fix + no_prefix (abstain impact)", dict(retriever="minilm", max_words=150, include_prefix=False, rerank=True)),
        ("truncation_fix + pool=25 + top_k=5", dict(retriever="minilm", max_words=150, include_prefix=True, pool_size=25, top_k=5, rerank=True)),
        ("truncation_fix + query_prefix", dict(retriever="minilm", max_words=150, include_prefix=True, query_prefix="Represent this question for retrieving university rules: ", rerank=True)),
        ("hybrid_minilm (RRF) + unsplit", dict(retriever="hybrid_minilm", pool_size=20, rerank=True)),
        ("weighted_minilm (alpha=0.50) + max_words=150", dict(retriever="weighted_hybrid_minilm", fusion_alpha=0.50, max_words=150, include_prefix=True, pool_size=20, rerank=True)),
        ("weighted_minilm (alpha=0.65) + max_words=150", dict(retriever="weighted_hybrid_minilm", fusion_alpha=0.65, max_words=150, include_prefix=True, pool_size=20, rerank=True)),
        ("hybrid_minilm + CrossEncoder (pool=20, max_words=150)", dict(retriever="hybrid_minilm", max_words=150, include_prefix=True, pool_size=20, rerank="cross_encoder")),
    ]

    tune_results = []
    for name, cfg in tune_configs:
        res = _eval_cfg(name, cfg, tune)
        tune_results.append({k: v for k, v in res.items() if k != "per_question"})

    # Pick top pure-MiniLM fix and top hybrid-MiniLM fix strictly on TUNE metrics
    pure_candidates = [r for r in tune_results if r["config"].get("retriever") == "minilm" and not r["name"].startswith("baseline")]
    hybrid_candidates = [r for r in tune_results if r["config"].get("retriever") != "minilm"]
    best_pure = max(pure_candidates, key=lambda r: (r["metrics"]["answer_acc"], r["metrics"]["recall_at_k"], r["metrics"]["citation_acc"]))
    best_hybrid = max(hybrid_candidates, key=lambda r: (r["metrics"]["answer_acc"], r["metrics"]["recall_at_k"], r["metrics"]["citation_acc"]))

    # Final evaluation ONLY ONCE on untouched HELD-OUT split (n=43)
    held_specs = [
        ("Offline Reference: Hybrid (BM25 + TF-IDF SVD) + heuristic", dict(retriever="hybrid", rerank=True)),
        ("Baseline Neural: MiniLM + heuristic (unsplit)", dict(retriever="minilm", rerank=True)),
        ("Baseline Neural: MiniLM + CrossEncoder (unsplit)", dict(retriever="minilm", rerank="cross_encoder")),
        (f"Tune-Selected Pure MiniLM ({best_pure['name']})", best_pure["config"]),
        (f"Tune-Selected Hybrid MiniLM ({best_hybrid['name']})", best_hybrid["config"]),
    ]
    held_results = [_eval_cfg(nm, cf, held_out) for nm, cf in held_specs]

    # Paired bootstrap test on held-out: Baseline MiniLM vs Tune-Selected Hybrid MiniLM & Pure MiniLM vs Offline Reference
    ref_pq = held_results[0]["per_question"]
    base_minilm_pq = held_results[1]["per_question"]
    tuned_pure_pq = held_results[3]["per_question"]
    tuned_hyb_pq = held_results[4]["per_question"]
    paired_held = []
    for label_a, pq_a, label_b, pq_b in [
        ("Baseline MiniLM", base_minilm_pq, "Tune-Selected Pure MiniLM", tuned_pure_pq),
        ("Baseline MiniLM", base_minilm_pq, "Tune-Selected Hybrid MiniLM", tuned_hyb_pq),
        ("Offline Hybrid Reference", ref_pq, "Tune-Selected Hybrid MiniLM", tuned_hyb_pq),
    ]:
        for metric, extract_fn in [
            ("recall_at_k", lambda pq: [int(r["recall_hit"]) for r in pq if r["answerable"]]),
            ("answer_acc", lambda pq: [int(r["answer_ok"]) for r in pq if r["answerable"]]),
        ]:
            t = paired_bootstrap_test(extract_fn(pq_a), extract_fn(pq_b), seed=42)
            paired_held.append({"from": label_a, "to": label_b, "metric": metric, **t})

    report = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "seed": seed,
        "split": {"tune_total": len(tune), "held_out_total": len(held_out)},
        "truncation_audit": trunc,
        "tune_results": tune_results,
        "selected_on_tune": {"best_pure_minilm": best_pure["name"], "best_hybrid_minilm": best_hybrid["name"]},
        "held_out_results": [{k: v for k, v in r.items() if k != "per_question"} for r in held_results],
        "held_out_paired_tests": paired_held,
    }

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "neural_diagnosis.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    lines = [
        "# FindSRM Neural Retrieval & Cross-Encoder Diagnosis",
        "",
        f"_Generated: {report['updated_at']} | Fixed Stratified Split (seed={seed}): Tune n={len(tune)}, Held-Out n={len(held_out)}_",
        "",
        "## 1. Implementation Root-Cause Audit (Truncation)",
        "",
        f"- **Model limit (`{trunc['model_name']}`):** `max_seq_length = {trunc['max_seq_length']}` subword tokens.",
        f"- **Unsplit Paragraph Chunks (`{trunc['unsplit_chunks']}` chunks):** **`{trunc['unsplit_truncated_count']}` / `{trunc['unsplit_chunks']}` ({trunc['unsplit_truncated_pct']}%) exceed {trunc['max_seq_length']} tokens** (max `{trunc['unsplit_max_tokens']}` tokens) — silently losing tail clauses.",
        f"- **Truncated Fix (`max_words=150, include_prefix=False` -> `{trunc['capped150_chunks']}` chunks):** `{trunc['capped150_truncated_count']}` truncated (**`{trunc['capped150_truncated_pct']}%`**, max `{trunc['capped150_max_tokens']}` tokens).",
        "",
        "## 2. Controlled Exploration on TUNE Split (n=43)",
        "",
        "| Configuration | Recall@k | MRR | Answer Acc | Citation Acc | Abstain Acc | ms/q |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tune_results:
        m = r["metrics"]
        lines.append(f"| {r['name']} | {m['recall_at_k']:.2f} | {m['mrr']:.2f} | {m['answer_acc']:.2f} | {m['citation_acc']:.2f} | {m['abstain_acc']:.2f} | {m['ms_per_q']:.1f} |")

    lines.extend([
        "",
        "## 3. Untouched HELD-OUT Evaluation (n=43, 95% Bootstrap CIs)",
        "",
        "| System | Recall@k (95% CI) | MRR (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Abstain Acc (95% CI) | ms/q |",
        "|---|---|---|---|---|---|---:|",
    ])
    for r in held_results:
        m = r["metrics"]
        c = r["cis"]
        fmt = lambda k: f"{c[k]['mean']:.2f} [{c[k]['low']:.2f}, {c[k]['high']:.2f}]"
        lines.append(f"| {r['name']} | {fmt('recall_at_k')} | {fmt('mrr')} | {fmt('answer_acc')} | {fmt('citation_acc')} | {fmt('abstain_acc')} | {m['ms_per_q']:.1f} |")

    lines.extend(["", "## 4. Held-Out Paired Bootstrap Significance Tests", "", "| Comparison | Metric | n | Delta | 95% CI | p-val | Sig? |", "|---|---|---:|---:|---|---:|---|"])
    for p in paired_held:
        lines.append(f"| {p['from']} -> {p['to']} | `{p['metric']}` | {p['n_pairs']} | {p['delta']:+.3f} | [{p['ci_low']:+.3f}, {p['ci_high']:+.3f}] | {p['p_value']:.4f} | {'YES' if p['significant'] else 'no'} |")

    with open(os.path.join(out_dir, "neural_diagnosis.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()
    rep = run_diagnostic(seed=args.seed, out_dir=args.out_dir)
    print(f"Truncation raw={rep['truncation_audit']['unsplit_truncated_pct']}% -> capped={rep['truncation_audit']['capped150_truncated_pct']}%")
    print("Selected on tune:", rep["selected_on_tune"])
    for r in rep["held_out_results"]:
        print("HELD-OUT:", r["name"], r["metrics"])


if __name__ == "__main__":
    main()
