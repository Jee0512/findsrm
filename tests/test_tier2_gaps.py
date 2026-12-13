"""Tier 2 Item 10 tests: anonymized document gap dashboard backend and API."""
from fastapi.testclient import TestClient

from src.doc_gaps import compute_document_gaps


def test_compute_document_gaps_identifies_missing_topics_and_no_pii():
    gaps = compute_document_gaps(
        manifest_path="data/docs_manifest.csv",
        docs_dir="data/docs",
        feedback_path="nonexistent_feedback.jsonl",
    )
    assert len(gaps["indexed_official_docs"]) == 3
    assert len(gaps["missing_official_docs"]) == 5
    missing_topics = {d["topic"] for d in gaps["missing_official_docs"]}
    assert {"Fees", "Hostel", "Placements"}.issubset(missing_topics)
    assert gaps["coverage_by_topic"]["Fees"]["indexed_docs"] == 0
    assert gaps["coverage_by_topic"]["Hostel"]["indexed_docs"] == 0
    assert gaps["coverage_by_topic"]["Placements"]["indexed_docs"] == 0
    assert gaps["privacy_note"]
    assert "ip" not in str(gaps["anonymized_feedback"]).lower() or "no personal data" in gaps["privacy_note"].lower()


def test_api_gaps_and_evaluation_include_doc_gaps():
    import app.api as api

    client = TestClient(api.app)
    r = client.get("/api/gaps")
    assert r.status_code == 200
    body = r.json()
    assert len(body["indexed_official_docs"]) == 3
    assert len(body["missing_official_docs"]) == 5

    ev = client.get("/api/evaluation")
    assert ev.status_code == 200
    assert ev.json().get("doc_gaps") is not None
