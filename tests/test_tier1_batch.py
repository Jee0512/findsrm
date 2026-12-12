"""Tier 1 Item 1 tests: batch & programme chunk tagging, batch-aware retrieval, and clarification."""
from src.ingest import build_chunks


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
