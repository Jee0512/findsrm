"""Tests for scripts/summarize_user_study.py (SUS 0-100 computation and task metrics)."""
import csv

from scripts.summarize_user_study import compute_sus_score, summarize_user_study_csv


def test_sus_formula_and_csv_summary(tmp_path):
    # Perfect 5/1 alternating pattern -> SUS 100.0
    perfect = [5, 1, 5, 1, 5, 1, 5, 1, 5, 1]
    assert compute_sus_score(perfect) == 100.0

    # Neutral all-3 -> SUS 50.0
    neutral = [3] * 10
    assert compute_sus_score(neutral) == 50.0

    csv_path = tmp_path / "study.csv"
    fieldnames = [
        "participant_id",
        "tasks_completed",
        "tasks_total",
        "avg_task_sec",
        *[f"sus_{i}" for i in range(1, 11)],
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerow({"participant_id": "P1", "tasks_completed": 5, "tasks_total": 5, "avg_task_sec": 42, **{f"sus_{i}": v for i, v in enumerate(perfect, 1)}})
        w.writerow({"participant_id": "P2", "tasks_completed": 4, "tasks_total": 5, "avg_task_sec": 58, **{f"sus_{i}": v for i, v in enumerate(neutral, 1)}})

    rep = summarize_user_study_csv(str(csv_path))
    assert rep["participants"] == 2
    assert rep["sus_score"]["mean"] == 75.0
    assert rep["task_completion_rate"]["mean"] == 0.9
