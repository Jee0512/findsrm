"""Tier 1 Item 4 tests: feedback-to-evaluation review tool and anonymized API summary."""
import json

from fastapi.testclient import TestClient

from src.review_feedback import export_golden_candidates, load_feedback, summarize_feedback


def test_feedback_review_summary_and_golden_export(tmp_path):
    fb_path = tmp_path / "feedback.jsonl"
    rows = [
        {
            "timestamp": "2026-12-13T05:00:00Z",
            "request_id": "req1",
            "rating": "up",
            "comment": None,
            "question": "What is minimum attendance?",
            "topic": "Academics",
            "batch": "2020",
            "abstained": False,
        },
        {
            "timestamp": "2026-12-13T05:01:00Z",
            "request_id": "req2",
            "rating": "down",
            "comment": "Wrong regulation year cited",
            "question": "What is MCA 2024 attendance rule?",
            "topic": "Academics",
            "batch": "2024",
            "abstained": False,
        },
        {
            "timestamp": "2026-12-13T05:02:00Z",
            "request_id": "req3",
            "rating": "down",
            "comment": "Hostel curfew missing",
            "question": "What is hostel curfew time?",
            "topic": "Hostel",
            "batch": None,
            "abstained": True,
        },
    ]
    fb_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    loaded = load_feedback(str(fb_path))
    assert len(loaded) == 3

    summary = summarize_feedback(loaded)
    assert summary["total"] == 3
    assert summary["up"] == 1
    assert summary["down"] == 2
    assert summary["down_by_topic"]["Hostel"] == 1
    assert len(summary["flagged_items"]) == 2
    # Must not expose any IP or personal fields
    for item in summary["flagged_items"]:
        assert "ip" not in item and "email" not in item and "user" not in item

    out_jsonl = tmp_path / "draft_from_feedback.jsonl"
    exported = export_golden_candidates(loaded, str(out_jsonl))
    assert len(exported) == 2
    assert out_jsonl.exists()
    parsed = [json.loads(ln) for ln in out_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert all(p["needs_review"] is True for p in parsed)
    assert parsed[0]["question"] == "What is MCA 2024 attendance rule?"


def test_api_feedback_summary_endpoint(tmp_path, monkeypatch):
    import app.api as api

    fb_path = tmp_path / "fb.jsonl"
    monkeypatch.setattr(api, "FEEDBACK_PATH", str(fb_path))
    api.reset_runtime_metrics()
    client = TestClient(api.app)

    res = client.post(
        "/feedback",
        json={
            "request_id": "abc123",
            "rating": "down",
            "comment": "Missed table value",
            "question": "What is Sem 3 start date?",
            "topic": "Academics",
            "abstained": False,
        },
    )
    assert res.status_code == 200

    s_res = client.get("/api/feedback/summary")
    assert s_res.status_code == 200
    body = s_res.json()
    assert body["total"] == 1
    assert body["down"] == 1
    assert body["flagged_items"][0]["question"] == "What is Sem 3 start date?"
