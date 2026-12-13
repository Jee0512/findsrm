"""Summarize classmate usability & SUS questionnaire responses with 95% bootstrap CIs.

Never invents participant scores. Expects a CSV filled by real participants:
    participant_id,tasks_completed,tasks_total,avg_task_sec,sus_1,...,sus_10

Usage:
    python scripts/summarize_user_study.py --csv data/user_study_responses.csv
"""
import argparse
import csv
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.stats import bootstrap_ci


def compute_sus_score(items):
    """Compute Brooke (1996) 0-100 System Usability Scale score from 10 1-5 items."""
    if len(items) != 10:
        raise ValueError(f"Expected 10 SUS items, got {len(items)}")
    total = 0.0
    for idx, raw in enumerate(items, 1):
        val = float(raw)
        if not (1.0 <= val <= 5.0):
            raise ValueError(f"SUS item {idx} out of [1, 5]: {val}")
        total += (val - 1.0) if idx % 2 == 1 else (5.0 - val)
    return round(total * 2.5, 2)


def summarize_user_study_csv(csv_path):
    """Read participant CSV and return aggregated SUS, completion rate, and timing with 95% CIs."""
    if not csv_path or not os.path.isfile(csv_path):
        return {
            "status": "NOT YET RUN",
            "participants": 0,
            "note": f"No user study CSV found at {csv_path}. Collect participant responses first.",
        }

    sus_scores = []
    comp_rates = []
    task_secs = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            items = [row[f"sus_{i}"].strip() for i in range(1, 11) if (row.get(f"sus_{i}") or "").strip()]
            if len(items) == 10:
                sus_scores.append(compute_sus_score(items))
            done = (row.get("tasks_completed") or "").strip()
            tot = (row.get("tasks_total") or "").strip()
            if done and tot and float(tot) > 0:
                comp_rates.append(float(done) / float(tot))
            sec = (row.get("avg_task_sec") or "").strip()
            if sec:
                task_secs.append(float(sec))

    if not sus_scores:
        return {
            "status": "NOT YET RUN",
            "participants": 0,
            "note": f"{csv_path} contains 0 completed 10-item SUS rows.",
        }

    return {
        "status": "REAL (measured)",
        "participants": len(sus_scores),
        "sus_score": bootstrap_ci(sus_scores, seed=42),
        "task_completion_rate": bootstrap_ci(comp_rates, seed=43) if comp_rates else None,
        "median_task_sec": round(statistics.median(task_secs), 2) if task_secs else None,
        "mean_task_sec": bootstrap_ci(task_secs, seed=44) if task_secs else None,
    }


def main():
    ap = argparse.ArgumentParser(description="Summarize FindSRM classmate user study responses.")
    ap.add_argument("--csv", default="data/user_study_responses.csv")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    summary = summarize_user_study_csv(args.csv)
    print(json.dumps(summary, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
