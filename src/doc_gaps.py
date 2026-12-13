"""Tier 2 Item 10: Anonymized document gap dashboard backend for FindSRM.

Compares manifest official targets against currently indexed documents, highlights
missing topics/batches awaiting manual download, and aggregates non-PII feedback
counts (no IP addresses, usernames, or personal identifiers).

Usage:
    python -m src.doc_gaps
"""
import argparse
import csv
from datetime import datetime, timezone
import json
import os

from .ingest import build_chunks
from .review_feedback import load_feedback, summarize_feedback


def _stem(filename):
    return os.path.splitext(os.path.basename(filename or ""))[0].lower()


def compute_document_gaps(
    manifest_path="data/docs_manifest.csv",
    docs_dir="data/docs",
    feedback_path="data/feedback.jsonl",
):
    """Compute indexed vs missing official docs, topic gaps, and anonymized feedback totals."""
    chunks = build_chunks(docs_dir, strategy="paragraph", include_samples=False)
    chunks_by_stem = {}
    batches_present = set()
    for c in chunks:
        st = _stem(c.doc)
        chunks_by_stem.setdefault(st, []).append(c)
        ry = getattr(c, "regulation_year", "All")
        if ry not in ("", "All"):
            batches_present.add(ry)

    manifest_rows = []
    if manifest_path and os.path.isfile(manifest_path):
        with open(manifest_path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if (row.get("source_type") or "").strip().lower() == "official":
                    manifest_rows.append(row)

    indexed_docs = []
    missing_docs = []
    coverage_by_topic = {}
    for row in manifest_rows:
        topic = (row.get("topic") or "General").strip()
        fname = (row.get("file") or "").strip()
        st = _stem(fname)
        matched = chunks_by_stem.get(st, [])
        entry = coverage_by_topic.setdefault(
            topic,
            {"indexed_docs": 0, "missing_docs": 0, "chunks": 0},
        )
        if matched:
            c0 = matched[0]
            entry["indexed_docs"] += 1
            entry["chunks"] += len(matched)
            indexed_docs.append(
                {
                    "title": (row.get("title") or c0.title or c0.doc).strip(),
                    "doc": c0.doc,
                    "topic": topic,
                    "url": (row.get("url") or c0.url or "").strip(),
                    "updated": (c0.updated or row.get("date_downloaded") or "").strip(),
                    "regulation_year": getattr(c0, "regulation_year", "All"),
                    "programme": getattr(c0, "programme", "All"),
                    "chunks": len(matched),
                }
            )
        else:
            entry["missing_docs"] += 1
            missing_docs.append(
                {
                    "title": (row.get("title") or fname).strip(),
                    "expected_file": fname,
                    "topic": topic,
                    "url": (row.get("url") or "").strip(),
                    "action_needed": f"Download {fname} manually from the official SRMIST URL into data/raw_docs/ and ingest with src/add_docs.py.",
                }
            )

    fb_summary = summarize_feedback(load_feedback(feedback_path))
    return {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "privacy_note": "Aggregated document & topic coverage only — contains no personal data, IP addresses, or user identifiers.",
        "indexed_official_docs": indexed_docs,
        "missing_official_docs": missing_docs,
        "coverage_by_topic": coverage_by_topic,
        "indexed_batches": sorted(batches_present),
        "anonymized_feedback": {
            "total": fb_summary["total"],
            "up": fb_summary["up"],
            "down": fb_summary["down"],
            "abstained_down": fb_summary["abstained_down"],
            "down_by_topic": fb_summary["down_by_topic"],
        },
    }


def write_doc_gaps_reports(
    out_dir="results",
    manifest_path="data/docs_manifest.csv",
    docs_dir="data/docs",
    feedback_path="data/feedback.jsonl",
):
    gaps = compute_document_gaps(manifest_path=manifest_path, docs_dir=docs_dir, feedback_path=feedback_path)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "doc_gaps.json"), "w", encoding="utf-8") as f:
        json.dump(gaps, f, indent=2)

    lines = [
        "# FindSRM Document Coverage & Gap Report",
        "",
        f"_Generated: {gaps['updated_at']}_",
        "",
        f"> {gaps['privacy_note']}",
        "",
        f"- **Indexed Official Docs:** {len(gaps['indexed_official_docs'])}",
        f"- **Missing Official Docs (awaiting manual download):** {len(gaps['missing_official_docs'])}",
        f"- **Indexed Regulation Years:** {', '.join(gaps['indexed_batches']) or 'None'}",
        "",
        "## Coverage by Topic",
        "",
        "| Topic | Indexed Docs | Missing Docs | Indexed Chunks |",
        "|---|---:|---:|---:|",
    ]
    for topic, stats in gaps["coverage_by_topic"].items():
        lines.append(f"| {topic} | {stats['indexed_docs']} | {stats['missing_docs']} | {stats['chunks']} |")
    lines.extend(["", "## Missing Manifest Documents", ""])
    for m in gaps["missing_official_docs"]:
        lines.append(f"- **{m['topic']}** — `{m['expected_file']}` ({m['title']}): {m['url']}")
    with open(os.path.join(out_dir, "doc_gaps.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return gaps


def main():
    ap = argparse.ArgumentParser(description="Generate anonymized document gap report.")
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()
    gaps = write_doc_gaps_reports(out_dir=args.out_dir)
    print(f"Saved results/doc_gaps.json: indexed={len(gaps['indexed_official_docs'])}, missing={len(gaps['missing_official_docs'])}")


if __name__ == "__main__":
    main()
