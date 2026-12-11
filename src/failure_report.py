"""Detailed 5-category failure analysis for FindSRM.

Categories:
- retrieval miss : expected evidence absent from top-10 candidate pool
- ranking        : expected evidence in top-10 pool, but ranked outside top-k
- wrong abstain  : answerable question with evidence in top-k wrongly abstained
- generation     : evidence in top-k and answered, but missing required facts/citation
- missed abstain : unanswerable question failed to abstain (hallucination)

Usage:
    python -m src.failure_report
    python -m src.failure_report --golden data/golden.jsonl --top 10
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
import re

os.environ.setdefault("RAG_OFFLINE", "1")

from .evaluate import _citation_ok, _required_evidences, load_golden
from .pipeline import DEFAULT, RAG


def _norm(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()


def classify_failure(g, out, top_k_ctx, pool_ctx):
    """Return failure category + details dict, or None if the question passed."""
    if g["answerable"]:
        reqs = _required_evidences(g)
        in_pool = all(any(ev in _norm(c.text) for c in pool_ctx) for ev in reqs)
        in_topk = all(any(ev in _norm(c.text) for c in top_k_ctx) for ev in reqs)
        facts_ok = all(str(f).lower() in out["answer"].lower() for f in g.get("facts", []))
        cited_ok = _citation_ok(g, out)

        if not out["abstained"] and in_topk and facts_ok and cited_ok:
            return None

        if not in_pool:
            category = "retrieval miss"
            detail = f"Expected evidence not found in top-{len(pool_ctx)} candidate pool"
        elif not in_topk:
            category = "ranking"
            detail = f"Expected evidence found in top-{len(pool_ctx)} pool but ranked outside top-{len(top_k_ctx)}"
        elif out["abstained"]:
            category = "wrong abstain"
            detail = "Evidence was in top-k but abstention gate triggered"
        else:
            missing = [f for f in g.get("facts", []) if str(f).lower() not in out["answer"].lower()]
            category = "generation"
            detail = f"Missing fact(s): {', '.join(missing)}" if missing else "Citation check failed"

        return {
            "question": g["question"],
            "question_type": g.get("category", "single-fact"),
            "failure_category": category,
            "detail": detail,
            "expected_doc": g.get("doc"),
            "expected_page": g.get("page"),
            "expected_evidence": g.get("evidence", ""),
            "retrieved_chunks": [
                {"id": c.id, "page": getattr(c, "page", 1), "preview": c.text[:140]}
                for c in top_k_ctx
            ],
            "answer": out["answer"],
        }

    if out["abstained"]:
        return None
    return {
        "question": g["question"],
        "question_type": g.get("category", "unanswerable"),
        "failure_category": "missed abstain",
        "detail": "Failed to abstain on unanswerable question (hallucination)",
        "expected_doc": None,
        "expected_page": None,
        "expected_evidence": "",
        "retrieved_chunks": [
            {"id": c.id, "page": getattr(c, "page", 1), "preview": c.text[:140]}
            for c in top_k_ctx
        ],
        "answer": out["answer"],
    }


def analyze_failures(golden, cfg=None, include_samples=False):
    rag = RAG(include_samples=include_samples, **(cfg or DEFAULT))
    failures = []
    for g in golden:
        out = rag.ask(g["question"])
        top_k_ctx, pool_ctx = rag.retrieve(g["question"], return_pool=True)
        item = classify_failure(g, out, top_k_ctx, pool_ctx)
        if item:
            failures.append(item)

    counts = dict(Counter(f["failure_category"] for f in failures))
    return failures, counts


def format_failure_report_md(failures, counts, timestamp, golden_path, top_n=None):
    shown = failures[:top_n] if top_n else failures
    lines = [
        "# FindSRM Error Analysis & Failure Report",
        "",
        f"_Generated: {timestamp} | Golden: `{golden_path}` | Total failures: {len(failures)}_",
        "",
        "## Failure Counts by Category",
        "",
        "| Failure Category | Count |",
        "|---|---|",
    ]
    for cat in ("retrieval miss", "ranking", "wrong abstain", "generation", "missed abstain"):
        lines.append(f"| {cat} | {counts.get(cat, 0)} |")

    lines.extend(["", f"## Detailed Failures (showing {len(shown)} of {len(failures)})", ""])
    for idx, f in enumerate(shown, 1):
        chunks_str = ", ".join(f"`{c['id']}` (p.{c['page']})" for c in f["retrieved_chunks"]) or "none"
        lines.append(f"### {idx}. [{f['failure_category']}] {f['question']}")
        lines.append(f"- **Type / Detail:** `{f['question_type']}` — {f['detail']}")
        lines.append(f"- **Expected Evidence:** {f['expected_evidence'] or '(unanswerable)'} (`{f['expected_doc']}` p.{f['expected_page']})")
        lines.append(f"- **Retrieved Chunks:** {chunks_str}")
        if f["retrieved_chunks"]:
            lines.append(f"- **Top Chunk Preview:** {f['retrieved_chunks'][0]['preview']}...")
        lines.append(f"- **Predicted Answer:** {f['answer']}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Generate categorized failure report for FindSRM.")
    ap.add_argument("--golden", default="data/golden.jsonl")
    ap.add_argument("--top", type=int, default=10, help="Print top N failures to stdout")
    ap.add_argument("--include-samples", action="store_true")
    args = ap.parse_args()

    golden = load_golden(args.golden)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    failures, counts = analyze_failures(golden, include_samples=args.include_samples)

    md_all = format_failure_report_md(failures, counts, timestamp, args.golden, top_n=None)
    md_top = format_failure_report_md(failures, counts, timestamp, args.golden, top_n=args.top)

    os.makedirs("results", exist_ok=True)
    with open("results/failure_report.md", "w", encoding="utf-8") as f:
        f.write(md_all)
    with open("results/failure_report.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": timestamp,
                "golden_file": args.golden,
                "total_failures": len(failures),
                "counts_by_category": counts,
                "failures": failures,
            },
            f,
            indent=2,
        )
    print(md_top)
    print("Saved results/failure_report.md and results/failure_report.json")


if __name__ == "__main__":
    main()
