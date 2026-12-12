"""One-factor-at-a-time ablation study with fixed seeds and SVG + Chart.js figure export.

Usage:
    python -m src.ablation
    python -m src.ablation --golden data/golden.jsonl --seeds 0 1 2
"""
import argparse
from datetime import datetime, timezone
import html
import json
import math
import os

os.environ.setdefault("RAG_OFFLINE", "1")

from .evaluate import load_golden, run
from .pipeline import DEFAULT

METRICS = ("recall_at_k", "mrr", "answer_acc", "citation_acc", "faithfulness", "abstain_acc", "hallucination", "ms_per_q")

ABLATION_FACTORS = [
    (
        "chunking_strategy",
        "Chunking Strategy",
        [
            ("fixed (60/15)", dict(chunking="fixed", size=60, overlap=15)),
            ("paragraph", dict(chunking="paragraph")),
            ("sentence_window (3/1)", dict(chunking="sentence_window", window=3, overlap=1)),
            ("heading_aware (120/20)", dict(chunking="heading_aware", max_words=120, overlap=20)),
        ],
    ),
    (
        "chunk_size_overlap",
        "Chunk Size & Overlap",
        [
            ("fixed 40/10", dict(chunking="fixed", size=40, overlap=10)),
            ("fixed 60/15", dict(chunking="fixed", size=60, overlap=15)),
            ("fixed 100/25", dict(chunking="fixed", size=100, overlap=25)),
            ("sentence 2/0", dict(chunking="sentence_window", window=2, overlap=0)),
            ("sentence 3/1", dict(chunking="sentence_window", window=3, overlap=1)),
            ("sentence 5/2", dict(chunking="sentence_window", window=5, overlap=2)),
            ("heading 80/15", dict(chunking="heading_aware", max_words=80, overlap=15)),
            ("heading 120/20", dict(chunking="heading_aware", max_words=120, overlap=20)),
        ],
    ),
    (
        "retriever",
        "Retriever",
        [
            ("bm25", dict(retriever="bm25")),
            ("dense (TF-IDF+SVD)", dict(retriever="dense")),
            ("hybrid (RRF)", dict(retriever="hybrid")),
        ],
    ),
    (
        "reranker",
        "Reranker",
        [
            ("rerank=False", dict(rerank=False)),
            ("rerank=True", dict(rerank=True)),
        ],
    ),
    (
        "top_k",
        "Top-K Chunks",
        [
            ("top_k=1", dict(top_k=1)),
            ("top_k=3", dict(top_k=3)),
            ("top_k=5", dict(top_k=5)),
            ("top_k=8", dict(top_k=8)),
        ],
    ),
    (
        "abstain_threshold",
        "Abstain Threshold (min_coverage)",
        [
            ("min_cov=0.3", dict(min_coverage=0.3)),
            ("min_cov=0.4", dict(min_coverage=0.4)),
            ("min_cov=0.5", dict(min_coverage=0.5)),
            ("min_cov=0.6", dict(min_coverage=0.6)),
            ("min_cov=0.7", dict(min_coverage=0.7)),
        ],
    ),
    (
        "query_rewrite",
        "Query Rewriting",
        [
            ("rewrite=False", dict(query_rewrite=False)),
            ("rewrite=True", dict(query_rewrite=True)),
        ],
    ),
]


NEURAL_FACTOR = (
    "neural_models",
    "Offline vs Neural Embeddings & Cross-Encoder Reranker",
    [
        ("TF-IDF+SVD + heuristic", dict(retriever="dense", rerank=True)),
        ("MiniLM + heuristic", dict(retriever="minilm", rerank=True)),
        ("TF-IDF+SVD + CrossEncoder", dict(retriever="dense", rerank="cross_encoder")),
        ("MiniLM + CrossEncoder", dict(retriever="minilm", rerank="cross_encoder")),
        ("Hybrid (BM25+MiniLM) + CrossEncoder", dict(retriever="hybrid_minilm", rerank="cross_encoder")),
        ("LLM RAG (strict citations)", dict(_not_yet_run=True, note="Requires LLM_PROVIDER != none")),
        ("No-RAG LLM Baseline", dict(_not_yet_run=True, note="Requires LLM_PROVIDER != none")),
    ],
)


def _mean_std(vals):
    n = len(vals)
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / n
    return mean, math.sqrt(var)


def run_ablation(golden, seeds=(0, 1, 2), factors=None, include_samples=False):
    """Run each ablation factor independently, repeating stochastic retrievers across seeds."""
    factors = factors or ABLATION_FACTORS
    results = []

    for factor_id, factor_title, variants in factors:
        rows = []
        for label, overrides in variants:
            if overrides.get("_not_yet_run"):
                rows.append(
                    {
                        "label": label,
                        "overrides": overrides,
                        "num_seeds": 0,
                        "seeds": [],
                        "status": "NOT YET RUN",
                        "note": overrides.get("note", "Requires API key"),
                        "metrics": {m: {"mean": None, "std": None} for m in METRICS},
                    }
                )
                continue
            cfg = {**DEFAULT, **overrides}
            use_seeds = seeds if cfg["retriever"] in ("dense", "hybrid") else (seeds[0],)
            runs = []
            for sd in use_seeds:
                metrics, _, _ = run({**cfg, "seed": sd}, golden, include_samples=include_samples)
                runs.append(metrics)

            agg = {}
            for m in METRICS:
                mean, std = _mean_std([r[m] for r in runs])
                agg[m] = {"mean": round(mean, 4), "std": round(std, 4)}
            rows.append(
                {
                    "label": label,
                    "overrides": overrides,
                    "num_seeds": len(use_seeds),
                    "seeds": list(use_seeds),
                    "status": "COMPLETED",
                    "metrics": agg,
                }
            )
        results.append({"id": factor_id, "title": factor_title, "rows": rows})
    return results


def format_ablation_markdown(ablation_results, timestamp, golden_path, n_questions):
    lines = [
        "# FindSRM Ablation Study",
        "",
        f"_Generated: {timestamp} | Golden: `{golden_path}` ({n_questions} questions) | Default baseline: `{DEFAULT}`_",
        "",
    ]
    cols = ["recall_at_k", "mrr", "answer_acc", "citation_acc", "abstain_acc", "hallucination", "ms_per_q"]
    for factor in ablation_results:
        lines.append(f"## {factor['title']}")
        lines.append("")
        lines.append("| variant | seeds | " + " | ".join(cols) + " |")
        lines.append("|---|---|" + "---|" * len(cols))
        for r in factor["rows"]:
            if r.get("status") == "NOT YET RUN":
                lines.append(f"| {r['label']} | 0 | " + " | ".join(["NOT YET RUN"] * len(cols)) + " |")
                continue
            cells = []
            for c in cols:
                m = r["metrics"][c]["mean"]
                s = r["metrics"][c]["std"]
                if c == "ms_per_q":
                    cells.append(f"{m:.1f}±{s:.1f}" if s > 0.05 else f"{m:.1f}")
                else:
                    cells.append(f"{m:.2f}±{s:.2f}" if s >= 0.005 else f"{m:.2f}")
            lines.append(f"| {r['label']} | {r['num_seeds']} | " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)


def _render_svg_bar_chart(title, labels, series_dict, out_path):
    """Render a clean grouped SVG bar chart (zero external plotting dependencies)."""
    colors = {"recall_at_k": "#4f46e5", "mrr": "#0ea5e9", "answer_acc": "#10b981", "hallucination": "#f43f5e"}
    keys = [k for k in ("recall_at_k", "mrr", "answer_acc", "hallucination") if k in series_dict]

    width, height = 760, 340
    pad_l, pad_r, pad_t, pad_b = 54, 24, 54, 72
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    n_groups = max(1, len(labels))
    group_w = plot_w / n_groups
    bar_w = min(22.0, (group_w * 0.72) / max(1, len(keys)))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="font-family:system-ui,Segoe UI,sans-serif;background:#ffffff">',
        f'<text x="{pad_l}" y="26" font-size="15" font-weight="700" fill="#0f172a">{html.escape(title)}</text>',
    ]

    # Legend
    lx = pad_l
    for k in keys:
        parts.append(f'<rect x="{lx}" y="36" width="10" height="10" rx="2" fill="{colors[k]}"/>')
        parts.append(f'<text x="{lx + 14}" y="45" font-size="11" fill="#334155">{html.escape(k)}</text>')
        lx += 110

    # Grid lines (0.0 to 1.0)
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = pad_t + plot_h * (1.0 - tick)
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" font-size="10" text-anchor="end" fill="#64748b">{tick:.2f}</text>')

    # Bars
    for gi, lbl in enumerate(labels):
        gx = pad_l + gi * group_w + (group_w - len(keys) * bar_w) / 2
        for bi, k in enumerate(keys):
            val = max(0.0, min(1.0, series_dict[k][gi]))
            bh = val * plot_h
            bx = gx + bi * bar_w
            by = pad_t + plot_h - bh
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 2:.1f}" height="{bh:.1f}" rx="2" fill="{colors[k]}"/>')
        cx = pad_l + gi * group_w + group_w / 2
        parts.append(f'<text x="{cx:.1f}" y="{height - pad_b + 18}" font-size="10.5" text-anchor="middle" fill="#1e293b">{html.escape(lbl)}</text>')

    parts.append("</svg>")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


def export_figures(ablation_results, out_dir="results/figures"):
    os.makedirs(out_dir, exist_ok=True)
    charts_data = {}
    chart_targets = {"chunking_strategy", "retriever", "top_k", "abstain_threshold", "neural_models"}

    for factor in ablation_results:
        fid = factor["id"]
        completed_rows = [r for r in factor["rows"] if r.get("status", "COMPLETED") != "NOT YET RUN"]
        labels = [r["label"] for r in completed_rows]
        series = {
            m: [round(r["metrics"][m]["mean"], 4) for r in completed_rows]
            for m in ("recall_at_k", "mrr", "answer_acc", "citation_acc", "abstain_acc", "hallucination")
        }
        charts_data[fid] = {"title": factor["title"], "labels": labels, "series": series}
        if fid in chart_targets and labels:
            _render_svg_bar_chart(
                f"Ablation: {factor['title']}",
                labels,
                series,
                os.path.join(out_dir, f"ablation_{fid}.svg"),
            )

    with open(os.path.join(out_dir, "charts_data.json"), "w", encoding="utf-8") as f:
        json.dump(charts_data, f, indent=2)
    return charts_data


def write_headline_summary(neural_factor, timestamp, out_dir="results"):
    """Write headline comparison table marking real neural runs vs NOT YET RUN LLM items."""
    completed = [r for r in neural_factor["rows"] if r.get("status", "COMPLETED") == "COMPLETED"]
    offline_row = next((r for r in completed if "TF-IDF+SVD + heuristic" in r["label"]), completed[0])
    neural_only = [r for r in completed if ("MiniLM" in r["label"] or "CrossEncoder" in r["label"])] or completed
    best_neural = max(
        neural_only,
        key=lambda r: (r["metrics"]["answer_acc"]["mean"], r["metrics"]["mrr"]["mean"], r["metrics"]["recall_at_k"]["mean"]),
    )

    headline_rows = [
        {
            "system": f"Offline RAG ({offline_row['label']})",
            "status": "REAL (measured)",
            "recall_at_k": offline_row["metrics"]["recall_at_k"]["mean"],
            "mrr": offline_row["metrics"]["mrr"]["mean"],
            "answer_acc": offline_row["metrics"]["answer_acc"]["mean"],
            "citation_acc": offline_row["metrics"]["citation_acc"]["mean"],
            "abstain_acc": offline_row["metrics"]["abstain_acc"]["mean"],
            "hallucination": offline_row["metrics"]["hallucination"]["mean"],
            "ms_per_q": offline_row["metrics"]["ms_per_q"]["mean"],
        },
        {
            "system": f"Best Neural RAG ({best_neural['label']})",
            "status": "REAL (measured)",
            "recall_at_k": best_neural["metrics"]["recall_at_k"]["mean"],
            "mrr": best_neural["metrics"]["mrr"]["mean"],
            "answer_acc": best_neural["metrics"]["answer_acc"]["mean"],
            "citation_acc": best_neural["metrics"]["citation_acc"]["mean"],
            "abstain_acc": best_neural["metrics"]["abstain_acc"]["mean"],
            "hallucination": best_neural["metrics"]["hallucination"]["mean"],
            "ms_per_q": best_neural["metrics"]["ms_per_q"]["mean"],
        },
        {
            "system": "LLM RAG (strict [n] citations)",
            "status": "NOT YET RUN",
            "note": "Requires LLM_PROVIDER != none (API key or local Ollama)",
        },
        {
            "system": "No-RAG LLM Baseline (no documents)",
            "status": "NOT YET RUN",
            "note": "Requires LLM_PROVIDER != none (API key or local Ollama)",
        },
        {
            "system": "LLM-as-Judge (1-5 faithfulness & relevance + human agreement)",
            "status": "NOT YET RUN",
            "note": "Requires LLM_PROVIDER != none and scored data/human_scores_15.csv",
        },
    ]

    md_lines = [
        "# FindSRM Stage 5 Headline Comparison",
        "",
        f"_Generated: {timestamp}_",
        "",
        "| System | Status | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in headline_rows:
        if r["status"] == "NOT YET RUN":
            md_lines.append(f"| {r['system']} | **NOT YET RUN** | — | — | — | — | — | — | — |")
        else:
            md_lines.append(
                f"| {r['system']} | {r['status']} | {r['recall_at_k']:.2f} | {r['mrr']:.2f} | "
                f"{r['answer_acc']:.2f} | {r['citation_acc']:.2f} | {r['abstain_acc']:.2f} | "
                f"{r['hallucination']:.2f} | {r['ms_per_q']:.1f} |"
            )

    with open(os.path.join(out_dir, "headline_results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")
    with open(os.path.join(out_dir, "headline_results.json"), "w", encoding="utf-8") as f:
        json.dump({"updated_at": timestamp, "rows": headline_rows}, f, indent=2)
    return headline_rows


def main():
    ap = argparse.ArgumentParser(description="Run one-factor-at-a-time ablation study for FindSRM.")
    ap.add_argument("--golden", default="data/golden.jsonl")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--include-samples", action="store_true")
    ap.add_argument("--include-neural", action="store_true", help="Include MiniLM + CrossEncoder variants")
    ap.add_argument("--only-neural", action="store_true", help="Run neural comparison and merge into existing ablation.json")
    args = ap.parse_args()

    golden = load_golden(args.golden)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    if args.only_neural:
        neural_res = run_ablation(golden, seeds=tuple(args.seeds), factors=[NEURAL_FACTOR], include_samples=args.include_samples)
        existing = []
        if os.path.isfile("results/ablation.json"):
            with open("results/ablation.json", encoding="utf-8") as f:
                existing = [fac for fac in json.load(f).get("factors", []) if fac["id"] != "neural_models"]
        ablation_results = existing + neural_res
        write_headline_summary(neural_res[0], timestamp, out_dir="results")
    else:
        factors = ABLATION_FACTORS + ([NEURAL_FACTOR] if args.include_neural else [])
        ablation_results = run_ablation(golden, seeds=tuple(args.seeds), factors=factors, include_samples=args.include_samples)
        if args.include_neural:
            write_headline_summary(ablation_results[-1], timestamp, out_dir="results")

    md = format_ablation_markdown(ablation_results, timestamp, args.golden, len(golden))

    os.makedirs("results", exist_ok=True)
    with open("results/ablation.md", "w", encoding="utf-8") as f:
        f.write(md)
    with open("results/ablation.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": timestamp,
                "golden_file": args.golden,
                "num_questions": len(golden),
                "seeds": args.seeds,
                "factors": ablation_results,
            },
            f,
            indent=2,
        )
    export_figures(ablation_results, out_dir="results/figures")
    print(md)
    print("Saved results/ablation.md, results/ablation.json, and results/figures/")


if __name__ == "__main__":
    main()
