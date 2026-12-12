"""Tier 1 Item 1 tests: batch & programme chunk tagging, batch-aware retrieval, and clarification."""
from fastapi.testclient import TestClient

from src.evaluate import eval_batch_accuracy, load_golden
from src.ingest import build_chunks
from src.pipeline import RAG


def test_chunk_batch_and_programme_tagging_from_real_docs():
    chunks = build_chunks("data/docs", strategy="paragraph", include_samples=False)
    assert chunks, "Expected official production chunks"

    by_doc = {}
    for c in chunks:
        assert hasattr(c, "regulation_year") and c.regulation_year
        assert hasattr(c, "programme") and c.programme
        by_doc.setdefault(c.doc, set()).add((c.regulation_year, c.programme))

    assert ("2020", "MCA") in by_doc.get("mca_pg_regulations.md", set())
    assert ("2025", "UG/PG") in by_doc.get("academic-calendar-2025-2026-fsh.md", set())
    assert ("All", "All") in by_doc.get("examination-policy.md", set())


def test_batch_preference_and_clarification_on_multibatch_corpus(tmp_path):
    (tmp_path / "mca_2020.md").write_text(
        "---\ntitle: MCA Regulations 2020\ntopic: Academics\nupdated: 2026-12-01\n---\n"
        "<!-- page: 1 -->\n\n"
        "ACADEMIC REGULATIONS-2020 MASTER OF COMPUTER APPLICATIONS (M.C.A). "
        "Minimum attendance required is 75% in all courses added together.\n",
        encoding="utf-8",
    )
    (tmp_path / "mca_2024.md").write_text(
        "---\ntitle: MCA Regulations 2024\ntopic: Academics\nupdated: 2026-12-01\n---\n"
        "<!-- page: 1 -->\n\n"
        "ACADEMIC REGULATIONS-2024 MASTER OF COMPUTER APPLICATIONS (M.C.A). "
        "Minimum attendance required is 80% in all courses added together.\n",
        encoding="utf-8",
    )

    rag = RAG(docs_dir=str(tmp_path), include_samples=False)
    assert set(rag.batches()) == {"2020", "2024"}

    out_2020 = rag.ask("What is the minimum attendance required?", batch="2020")
    assert out_2020["needs_batch"] is False
    assert "75%" in out_2020["answer"]
    assert all(s["regulation_year"] == "2020" for s in out_2020["sources"])

    out_2024 = rag.ask("What is the minimum attendance required?", batch="2024")
    assert out_2024["needs_batch"] is False
    assert "80%" in out_2024["answer"]
    assert all(s["regulation_year"] == "2024" for s in out_2024["sources"])

    out_unset = rag.ask("What is the minimum attendance required?", batch=None)
    assert out_unset["needs_batch"] is True
    assert "batch" in out_unset["answer"].lower()
    assert set(out_unset["available_batches"]) == {"2020", "2024"}


def test_real_corpus_batch_eval_and_missing_batch_warning():
    rag = RAG(docs_dir="data/docs", include_samples=False)
    cases = load_golden("data/golden_batch.jsonl")
    report = eval_batch_accuracy(rag, cases)
    assert report["total"] == len(cases)
    assert report["regulation_accuracy"] >= 0.90

    # Selecting 2025 for MCA regulations when only 2020 is indexed discloses mismatch honestly
    out_2025_mca = rag.ask("What is the summer internship duration for MCA students?", batch="2025")
    assert out_2025_mca["abstained"] is False
    assert out_2025_mca["batch_note"]
    assert "2020" in out_2025_mca["batch_note"]


def test_api_and_ui_batch_selector():
    import app.api as api

    client = TestClient(api.app)
    b = client.get("/batches")
    assert b.status_code == 200
    assert "2020" in b.json()["indexed_batches"]

    r_clarify = client.post("/ask", json={"question": "What is the minimum attendance required to write the end semester exam?"})
    assert r_clarify.status_code == 200
    assert r_clarify.json()["needs_batch"] is True

    r_2020 = client.post(
        "/ask",
        json={"question": "What is the minimum attendance required to write the end semester exam?", "batch": "2020"},
    )
    assert r_2020.status_code == 200
    body = r_2020.json()
    assert body["needs_batch"] is False
    assert "75%" in body["answer"]
    assert body["sources"][0]["regulation_year"] == "2020"

    html = client.get("/").text
    js = client.get("/static/app.js").text
    assert 'id="batch-select"' in html
    assert "batch-select" in js
