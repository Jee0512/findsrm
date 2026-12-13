"""Tier 1 Item 4: Feedback-to-evaluation review tool (no personal data stored or exposed).

Loads anonymized JSONL feedback logged by /feedback, aggregates thumbs-up / thumbs-down
counts, and exports flagged questions to a candidate JSONL file for golden-set review.

Usage:
    python -m src.review_feedback --feedback data/feedback.jsonl --export data/feedback_candidates.jsonl
"""
import argparse
from collections import Counter
import json
import os


def load_feedback(path="data/feedback.jsonl"):
    """Load feedback JSONL records safely, stripping any accidental PII fields."""
    if not path or not os.path.isfile(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            raw = line.strip()
            if not raw:
                continue
            try:
                rec = json.loads(raw)
            except Exception:
                continue
            rows.append(
                {
                    "timestamp": rec.get("timestamp", ""),
                    "request_id": rec.get("request_id", ""),
                    "rating": rec.get("rating", ""),
                    "comment": (rec.get("comment") or "").strip() or None,
                    "question": (rec.get("question") or "").strip() or None,
                    "topic": (rec.get("topic") or "All").strip() or "All",
                    "batch": (rec.get("batch") or "").strip() or None,
                    "abstained": rec.get("abstained"),
                }
            )
    return rows


def summarize_feedback(records, max_flagged=25):
    """Aggregate anonymized feedback counts and recent downvoted queries."""
    total = len(records)
    up = sum(1 for r in records if r.get("rating") == "up")
    down = sum(1 for r in records if r.get("rating") == "down")
    down_rows = [r for r in records if r.get("rating") == "down"]
    down_by_topic = dict(Counter((r.get("topic") or "All") for r in down_rows))
    abstained_down = sum(1 for r in down_rows if r.get("abstained") is True)
    flagged = [
        {
            "timestamp": r.get("timestamp", ""),
            "request_id": r.get("request_id", ""),
            "topic": r.get("topic") or "All",
            "batch": r.get("batch"),
            "abstained": r.get("abstained"),
            "question": r.get("question") or "(question not attached)",
            "comment": r.get("comment") or "",
        }
        for r in reversed(down_rows[-max_flagged:])
    ]
    return {
        "total": total,
        "up": up,
        "down": down,
        "up_rate": round(up / total, 4) if total else None,
        "abstained_down": abstained_down,
        "down_by_topic": down_by_topic,
        "flagged_items": flagged,
    }


def export_golden_candidates(records, out_path="data/feedback_candidates.jsonl"):
    """Write downvoted feedback entries into a golden_draft-compatible JSONL for human review."""
    candidates = []
    seen = set()
    for r in records:
        if r.get("rating") != "down":
            continue
        q = (r.get("question") or "").strip()
        key = q.lower() if q else r.get("request_id")
        if key in seen:
            continue
        seen.add(key)
        candidates.append(
            {
                "id": f"fb-{r.get('request_id') or len(candidates) + 1}",
                "question": q or f"[Review request {r.get('request_id')}]",
                "topic": r.get("topic") or "All",
                "batch": r.get("batch"),
                "feedback_comment": r.get("comment") or "",
                "abstained": r.get("abstained"),
                "answerable": None,
                "doc": None,
                "page": None,
                "evidence": "",
                "facts": [],
                "needs_review": True,
                "source": "user_feedback",
            }
        )
    if out_path:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            for item in candidates:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return candidates


def main():
    ap = argparse.ArgumentParser(description="Review anonymized user feedback and export evaluation candidates.")
    ap.add_argument("--feedback", default="data/feedback.jsonl")
    ap.add_argument("--export", default="")
    args = ap.parse_args()

    records = load_feedback(args.feedback)
    summary = summarize_feedback(records)
    print(json.dumps(summary, indent=2))
    if args.export:
        exported = export_golden_candidates(records, out_path=args.export)
        print(f"Exported {len(exported)} candidate review items to {args.export}")


if __name__ == "__main__":
    main()
