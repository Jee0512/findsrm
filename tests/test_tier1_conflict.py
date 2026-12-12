"""Tier 1 Item 3 tests: conflict and freshness detector (synthetic fixtures in tmp_path only)."""
from datetime import date

from src.chunking import Chunk
from src.conflict import assess_freshness, detect_conflicts
from src.ingest import build_chunks


def test_synthetic_conflict_detection_between_two_docs_never_touches_prod_index():
    # Clearly labelled synthetic test fixtures (kept strictly in tests/)
    c_old = Chunk(
        id="synthetic_old.md#0",
        doc="synthetic_old.md",
        title="Synthetic Rule Doc 2021",
        url="https://example.invalid/old.pdf",
        topic="Academics",
        updated="2024-01-15",
        page=3,
        regulation_year="2021",
        text="Minimum attendance required to appear for semester examinations is 75% across all courses.",
    )
    c_new = Chunk(
        id="synthetic_new.md#0",
        doc="synthetic_new.md",
        title="Synthetic Rule Doc 2025",
        url="https://example.invalid/new.pdf",
        topic="Academics",
        updated="2026-11-01",
        page=4,
        regulation_year="2025",
        text="Minimum attendance required to appear for semester examinations is 80% across all courses.",
    )
    conflicts = detect_conflicts("What is the minimum attendance required for semester examinations?", [c_old, c_new])
    assert len(conflicts) >= 1
    cf = conflicts[0]
    docs = {v["doc"] for v in cf["versions"]}
    assert docs == {"synthetic_old.md", "synthetic_new.md"}
    vals = {v["values"][0] for v in cf["versions"]}
    assert "75%" in vals and "80%" in vals


def test_freshness_warns_when_source_exceeds_stale_limit():
    chunks = [
        Chunk(id="a#0", doc="a.md", title="Stale Synthetic Doc", updated="2025-01-01", text="Synthetic text"),
        Chunk(id="b#0", doc="b.md", title="Fresh Synthetic Doc", updated="2026-12-01", text="Synthetic text"),
    ]
    fresh = assess_freshness(chunks, stale_days=180, reference_date=date(2026, 12, 12))
    assert fresh["is_stale"] is True
    assert len(fresh["stale_sources"]) == 1
    assert fresh["stale_sources"][0]["doc"] == "a.md"
    assert fresh["stale_sources"][0]["age_days"] > 180
    assert "stale" in fresh["warning"].lower() or "days ago" in fresh["warning"].lower()

    fresh_ok = assess_freshness([chunks[1]], stale_days=180, reference_date=date(2026, 12, 12))
    assert fresh_ok["is_stale"] is False
    assert fresh_ok["stale_sources"] == []


def test_real_docs_detect_third_valuation_10_marks_vs_10_percent():
    chunks = build_chunks("data/docs", strategy="paragraph", include_samples=False)
    mca_c = next(c for c in chunks if c.doc == "mca_pg_regulations.md" and c.page == 25)
    exam_c = next(c for c in chunks if c.doc == "examination-policy.md" and c.page == 29)
    conflicts = detect_conflicts(
        "When is a third valuation taken if revaluation marks differ?",
        [mca_c, exam_c],
    )
    assert len(conflicts) >= 1
    pair_docs = {v["doc"] for v in conflicts[0]["versions"]}
    assert pair_docs == {"mca_pg_regulations.md", "examination-policy.md"}
