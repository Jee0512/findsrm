"""Tier 2 Item 8 tests: structured academic calendar parser and answer enrichment."""
from fastapi.testclient import TestClient

from src.calendar_parser import extract_calendar_for_query, load_calendar_rows
from src.pipeline import RAG


def test_parse_real_fsh_calendar_rows():
    rows = load_calendar_rows("data/docs")
    assert len(rows) == 4
    by_sem = {r["sem"]: r for r in rows}
    assert by_sem["1"]["programs"] == "I Year UG and PG"
    assert by_sem["1"]["classes_commencement"] == "09/07/2025"
    assert by_sem["1"]["univ_theory_exam"] == "12/11/2025"
    assert by_sem["3"]["classes_commencement"] == "23/06/2025"
    assert by_sem["4"]["last_working_day"] == "02/04/2026"
    assert by_sem["4"]["univ_theory_exam"] == "22/04/2026"


def test_extract_calendar_for_query_and_pipeline_response():
    matched, summary = extract_calendar_for_query(
        "When do Semester 3 classes commence for II Year PG?",
        docs_dir="data/docs",
    )
    assert len(matched) == 1
    assert matched[0]["sem"] == "3"
    assert "23/06/2025" in summary

    rag = RAG(docs_dir="data/docs", include_samples=False)
    out = rag.ask(
        "When do Semester 1 classes and University Theory Exams commence in the FSH Academic Calendar 2025-2026?",
        batch="2025",
    )
    assert out["abstained"] is False
    assert "09/07/2025" in out["answer"]
    assert "12/11/2025" in out["answer"]
    assert len(out.get("calendar_events", [])) >= 1


def test_api_returns_calendar_events_on_calendar_query():
    import app.api as api

    api.reset_runtime_metrics()
    client = TestClient(api.app)
    res = client.post(
        "/ask",
        json={"question": "When is Last Working Day and Theory Exam for Semester 4 PG?", "batch": "2025"},
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body.get("calendar_events", [])) >= 1
    assert "02/04/2026" in body["answer"]
    assert "22/04/2026" in body["answer"]
