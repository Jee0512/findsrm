"""Unit tests for src/verify_golden.py automatic triage, coverage, and gap drafting."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.verify_golden import compute_coverage, verify_rows, write_triage_markdown


def test_verify_rows_catches_all_failure_types(tmp_path):
    rows = [
        # 1. Valid AUTO-PASS row (page 18 of mca_pg_regulations.md)
        {
            "question": "In SRMIST MCA Academic Regulations 2020 (page 18), what minimum percentage of attendance is required for end semester exams?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "A student must maintain an attendance record of at least 75% in all courses added together.",
            "facts": ["75"],
            "expected_answer": "A student must maintain at least 75% attendance in all courses added together.",
            "category": "numeric",
        },
        # 2. Wrong page (evidence is on p.18, not p.1)
        {
            "question": "What happens when a student has less than required attendance in MCA?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 1,
            "evidence": "students who have less than 75% attendance will not be permitted to appear",
            "facts": ["75"],
            "expected_answer": "Students with less than 75% attendance are not permitted to appear.",
            "category": "single-fact",
        },
        # 3. Fact check failure (expected_answer mentions Rs 500 not in evidence)
        {
            "question": "Who recommends condonation of attendance in rare and genuine MCA cases?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "a committee consisting of the concerned Head of the Institution and Head of the concerned Department will examine the case",
            "facts": ["committee"],
            "expected_answer": "A committee examines the case with a fee of Rs 500.",
            "category": "procedural",
        },
        # 4. Vague question
        {
            "question": "What is the rule?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "Every teaching staff member handling a class will take attendance",
            "facts": ["attendance"],
            "expected_answer": "Every teaching staff member takes attendance.",
            "category": "single-fact",
        },
        # 5. Near-duplicate of row #1
        {
            "question": "In SRMIST MCA Academic Regulations 2020 (page 18), what minimum percentage of attendance is needed for end semester exams?",
            "answerable": True,
            "doc": "mca_pg_regulations.md",
            "page": 18,
            "evidence": "A student must maintain an attendance record of at least 75% in all courses added together.",
            "facts": ["75"],
            "expected_answer": "At least 75% attendance.",
            "category": "numeric",
        },
        # 6. Rejected sample doc
        {
            "question": "What is the condonation fee per course in the sample file?",
            "answerable": True,
            "doc": "attendance.md",
            "page": 1,
            "evidence": "Rs 500 per course",
            "facts": ["500"],
            "expected_answer": "Rs 500 per course.",
            "category": "numeric",
        },
        # 7. Unanswerable row that actually overlaps strongly with corpus ("may be answerable")
        {
            "question": "What is the minimum attendance percentage required in MCA courses?",
            "answerable": False,
            "doc": None,
            "page": None,
            "evidence": "",
            "facts": [],
            "expected_answer": "I don't know.",
            "category": "unanswerable",
        },
        # 8. Truly unanswerable row
        {
            "question": "What is the cafeteria menu on Fridays?",
            "answerable": False,
            "doc": None,
            "page": None,
            "evidence": "",
            "facts": [],
            "expected_answer": "I don't know.",
            "category": "unanswerable",
        },
    ]

    report = verify_rows(rows, docs_dir="data/docs")
    assert len(report["auto_pass"]) == 2  # row 1 and row 8
    assert len(report["must_review"]) == 6

    reasons_by_row = {r["row_num"]: " | ".join(r["reasons"]) for r in report["must_review"]}
    assert "not found on page 1" in reasons_by_row[2]
    assert "missing from evidence" in reasons_by_row[3]
    assert "overly vague" in reasons_by_row[4] or "short" in reasons_by_row[4]
    assert "Near-duplicate of row #1" in reasons_by_row[5]
    assert "source_type=sample" in reasons_by_row[6]
    assert "May be answerable" in reasons_by_row[7]

    triage_file = tmp_path / "triage.md"
    cov = compute_coverage(rows, docs_dir="data/docs")
    write_triage_markdown(report, cov, out_path=str(triage_file))
    txt = triage_file.read_text(encoding="utf-8")
    assert "## A. AUTO-PASS" in txt
    assert "## B. MUST REVIEW" in txt
    assert "## C. SPOT-CHECK" in txt
