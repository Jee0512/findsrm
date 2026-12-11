"""Stage 1 pytest suite: raw_docs filtering, double-extension handling, manifest warnings,
scanned PDF detection, 4 chunking strategies, metadata preservation, and sample exclusion."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.add_docs import add_and_reindex, clean_stem
from src.chunking import STRATEGIES
from src.ingest import build_chunks
from src.pipeline import RAG


def _write_minimal_pdf(path, text):
    """Create a valid minimal single-page PDF using Helvetica text stream (or empty if text=='')."""
    stream_body = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET" if text else ""
    stream = stream_body.encode("latin1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        b"4 0 obj << /Length " + str(len(stream)).encode() + b" >> stream\n" + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for o in objs:
        offsets.append(len(buf))
        buf.extend(o)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        buf.extend(f"{off:010d} 00000 n \n".encode())
    buf.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    with open(path, "wb") as f:
        f.write(buf)


def test_ignores_readme_and_unknown_extensions_and_warns_manifest(tmp_path):
    raw_dir = tmp_path / "raw"
    docs_dir = tmp_path / "docs"
    raw_dir.mkdir()

    # Non-document files that must be ignored
    (raw_dir / "README.md").write_text("# Ignore me", encoding="utf-8")
    (raw_dir / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (raw_dir / "notes.docx").write_bytes(b"fake docx")

    # Double .pdf.pdf filename must not produce .pdf.md or .pdf.pdf
    _write_minimal_pdf(raw_dir / "mca_pg_regulations.pdf.pdf", "Minimum 75 percent attendance is mandatory in every semester.")
    _write_minimal_pdf(raw_dir / "scanned_scan.pdf", "")
    (raw_dir / "exam_notice.html").write_text(
        "<html><head><title>Exam Circular</title><script>alert(1)</script></head>"
        "<body><nav>Menu</nav><h1>Revaluation</h1>"
        "<p>Revaluation fee is Rs 1000 per paper within 5 working days.</p>"
        "<footer>Copyright</footer></body></html>",
        encoding="utf-8",
    )
    (raw_dir / "unlisted_note.txt").write_text(
        "# Unlisted Note\n\nHostel curfew is 9:00 PM for first year students.\n",
        encoding="utf-8",
    )

    manifest_csv = tmp_path / "manifest.csv"
    manifest_csv.write_text(
        "title,url,topic,date_downloaded,file,source_type\n"
        "\"MCA Regulations\",https://webstor.srmist.edu.in/mca.pdf,Academics,2026-12-11,mca_pg_regulations.pdf,official\n"
        "\"Exam Circular\",https://www.srmist.edu.in/coe/,Exams,2026-12-11,exam_notice.html,official\n"
        "\"Missing Doc\",https://www.srmist.edu.in/missing.pdf,Fees,,missing_doc.pdf,official\n"
        "\"Sample Fixture\",https://www.srmist.edu.in/,Academics,,attendance.md,sample\n",
        encoding="utf-8",
    )

    report, ingested, warnings = add_and_reindex(
        str(raw_dir),
        docs_dir=str(docs_dir),
        manifest_path=str(tmp_path / "index_meta.json"),
        manifest_csv=str(manifest_csv),
        default_topic="Academics",
        default_url="https://www.srmist.edu.in/",
        default_updated="2026-12-11",
    )

    assert sorted(report["ignored_files"]) == ["README.md", "logo.png", "notes.docx"]
    assert not (docs_dir / "README.md").exists()
    assert not (docs_dir / "mca_pg_regulations.pdf.md").exists()
    assert (docs_dir / "mca_pg_regulations.md").exists()
    assert clean_stem("mca_pg_regulations.pdf.pdf") == "mca_pg_regulations"
    assert len(ingested) == 3
    assert len(report["scanned_pdfs"]) == 1
    assert report["scanned_pdfs"][0]["file"] == "scanned_scan.pdf"
    assert report["empty_chunks"] == []
    # Warns on missing official manifest file and unlisted raw file, NOT on sample row
    assert any("missing_doc.pdf" in w for w in warnings)
    assert any("unlisted_note.txt" in w for w in warnings)
    assert not any("attendance.md" in w for w in warnings)


def test_all_four_chunking_strategies_and_metadata(tmp_path):
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "sample.md").write_text(
        "---\n"
        "title: Sample SRM Policy\n"
        "url: https://www.srmist.edu.in/academics/\n"
        "topic: Academics\n"
        "updated: 2025-07-15\n"
        "---\n"
        "<!-- page: 1 -->\n\n"
        "# Attendance Rules\n\n"
        "Students need **75 percent** attendance in every course. "
        "Medical leave requires a certificate within 7 days. "
        "On-duty attendance is capped at 10 percent.\n\n"
        "<!-- page: 2 -->\n\n"
        "## Condonation\n\n"
        "Students between 65 and 74 percent pay `Rs 500` per course for condonation. "
        "Below 65 percent results in detention.\n",
        encoding="utf-8",
    )

    for strat in ("fixed", "paragraph", "sentence_window", "heading_aware"):
        assert strat in STRATEGIES
        chunks = build_chunks(str(docs_dir), strategy=strat)
        assert len(chunks) >= 1
        for c in chunks:
            assert c.text.strip() != ""
            assert "**" not in c.text
            assert "`" not in c.text
            assert "#" not in c.text
            assert "<!-- page:" not in c.text
            assert c.doc == "sample.md"
            assert c.title == "Sample SRM Policy"
            assert c.url == "https://www.srmist.edu.in/academics/"
            assert c.topic == "Academics"
            assert c.updated == "2025-07-15"
            assert c.page >= 1
            assert c.section_heading != ""


def test_sample_docs_excluded_by_default():
    prod_chunks = build_chunks("data/docs", strategy="paragraph", include_samples=False)
    sample_included = build_chunks("data/docs", strategy="paragraph", include_samples=True)
    sample_names = set(os.listdir("data/sample_docs"))
    assert len(prod_chunks) >= 20
    assert all(c.source_type == "official" for c in prod_chunks)
    assert all(c.doc not in sample_names for c in prod_chunks)
    assert len(sample_included) > len(prod_chunks)

    rag_with_samples = RAG(docs_dir="data/docs", include_samples=True)
    out = rag_with_samples.ask("What is the condonation fee per course?")
    assert all(s["doc"] != "attendance.md" for s in out["source_docs"])


def test_production_docs_have_clean_chunks_and_metadata():
    for strat in ("fixed", "paragraph", "sentence_window", "heading_aware"):
        chunks = build_chunks("data/docs", strategy=strat)
        assert len(chunks) >= 20
        for c in chunks:
            assert c.text.strip(), f"Empty chunk {c.id} in {strat}"
            assert c.title and c.url and c.topic and c.updated, f"Missing metadata on {c.id}"
            assert c.page >= 1
            assert c.section_heading != ""
