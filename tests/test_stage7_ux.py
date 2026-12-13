"""Stage 7 UX tests: SSE streaming, follow-up memory, helpful no-answer guidance, privacy, and UI wiring."""
import json

from fastapi.testclient import TestClient

from src.pipeline import RAG, build_no_answer_help, resolve_followup_query


def test_followup_resolution_and_no_answer_help():
    history = [
        {
            "question": "What is the minimum attendance required for end semester exam?",
            "answer": "Minimum 75% attendance is required [1].",
            "topic": "Academics",
            "batch": "2020",
        }
    ]
    resolved = resolve_followup_query("What about condonation percentage?", history)
    assert "attendance" in resolved.lower()
    assert "condonation" in resolved.lower()

    rag = RAG(docs_dir="data/docs", include_samples=False)
    help_hostel = build_no_answer_help("What is the hostel curfew time on weekdays?", rag)
    assert "Hostel" in help_hostel["contact_office"] or "Student Affairs" in help_hostel["contact_office"]
    assert len(help_hostel["nearest_topics"]) >= 1
    assert len(help_hostel["suggested_questions"]) >= 2


def test_api_stream_followup_privacy_and_stage7_html_js():
    import app.api as api

    api.reset_runtime_metrics()
    client = TestClient(api.app)

    # Privacy endpoint
    pr = client.get("/privacy")
    assert pr.status_code == 200
    pb = pr.json()
    assert pb["stores_personal_data"] is False
    assert "unofficial" in pb["disclaimer"].lower()

    # Streaming SSE endpoint returns token + done events with grounded payload
    sr = client.post(
        "/ask/stream",
        json={
            "question": "What about condonation percentage?",
            "batch": "2020",
            "history": [
                {
                    "question": "What is the minimum attendance required to write the end semester exam?",
                    "answer": "Minimum 75% attendance is required [1].",
                    "topic": "Academics",
                    "batch": "2020",
                }
            ],
        },
    )
    assert sr.status_code == 200
    assert "text/event-stream" in sr.headers.get("content-type", "")
    text = sr.text
    assert "event: token" in text
    assert "event: done" in text
    done_lines = [ln for ln in text.splitlines() if ln.startswith("data: ")]
    done_payload = json.loads(done_lines[-1][6:])
    assert done_payload["abstained"] is False
    assert len(done_payload.get("followup_suggestions", [])) >= 1

    # No-answer response returns helpful guidance
    ar = client.post("/ask", json={"question": "Which banks provide education loans on campus?"})
    assert ar.status_code == 200
    ab = ar.json()
    assert ab["abstained"] is True
    assert ab["no_answer_help"]["contact_office"]
    assert len(ab["no_answer_help"]["suggested_questions"]) >= 2

    # Check Stage 7 UI accessibility, stop button, skeleton loader, privacy notice, and Eval panels
    html = client.get("/").text
    for tok in ("Skip to main content", 'id="stop-btn"', 'id="privacy-notice"', "Unofficial student project"):
        assert tok in html

    js = client.get("/static/app.js").text
    for tok in (
        "/ask/stream",
        "AbortController",
        "skeleton-loader",
        "no-answer-help",
        "followup_suggestions",
        "chatHistory",
        "feedback-review-section",
        "doc-gaps-section",
        "table-extract-section",
        "ArrowRight",
    ):
        assert tok in js
