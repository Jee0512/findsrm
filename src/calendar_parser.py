"""Tier 2 Item 8: Structured academic calendar parser and formatter for FindSRM.

Parses real SRMIST Academic Calendar Markdown files under data/docs/ into
structured semester milestone records without inventing any dates or rows.
"""
import glob
import os
import re

from .ingest import parse_front_matter

CALENDAR_ROW_RE = re.compile(
    r"(I+\s*(?:&\s*I+\s*)?Year\s+UG\s+and\s+(?:II\s+Year\s+)?PG)\s+"
    r"(1|2\s*&\s*3)\s+"
    r"([1-4])\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)\s+"
    r"(\d{2}/\d{2}/\d{4}|-)"
)

CALENDAR_TRIGGER_RE = re.compile(
    r"\b(calendar|semester|sem\s*[1-4]|commence|commencement|working\s+day|"
    r"enrolment|enrollment|internal\s+assessment|model\s+exam|practical\s+exam|"
    r"theory\s+exam|fsh|pg|ug)\b",
    re.IGNORECASE,
)


def parse_fsh_calendar(text, doc="academic-calendar-2025-2026-fsh.md", title=""):
    """Extract structured semester rows from a real SRMIST Academic Calendar document."""
    rows = []
    for m in CALENDAR_ROW_RE.finditer(text or ""):
        rows.append(
            {
                "doc": doc,
                "title": title or doc,
                "programs": re.sub(r"\s+", " ", m.group(1)).strip(),
                "year": re.sub(r"\s+", " ", m.group(2)).strip(),
                "sem": m.group(3).strip(),
                "course_enrolment": m.group(4).strip(),
                "classes_commencement": m.group(5).strip(),
                "ia_1": m.group(6).strip(),
                "ia_2": m.group(7).strip(),
                "ia_3": m.group(8).strip(),
                "model_exam": m.group(9).strip(),
                "univ_practical_exam": m.group(10).strip(),
                "last_working_day": m.group(11).strip(),
                "univ_theory_exam": m.group(12).strip(),
            }
        )
    return rows


def load_calendar_rows(docs_dir="data/docs"):
    """Load structured calendar rows from all academic-calendar*.md files in docs_dir."""
    if not docs_dir or not os.path.isdir(docs_dir):
        return []
    out = []
    for path in sorted(glob.glob(os.path.join(docs_dir, "*calendar*.md"))):
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        meta, body = parse_front_matter(raw)
        out.extend(
            parse_fsh_calendar(
                body,
                doc=os.path.basename(path),
                title=meta.get("title", os.path.basename(path)),
            )
        )
    return out


def format_calendar_summary(rows):
    """Render matched structured calendar rows into concise readable milestone lines."""
    if not rows:
        return ""
    lines = []
    for r in rows:
        lines.append(
            f"{r['programs']} (Year {r['year']}, Sem {r['sem']}): "
            f"Course Enrolment {r['course_enrolment']}, Classes Commencement {r['classes_commencement']}, "
            f"Model Exam {r['model_exam']}, Univ Practical Exam {r['univ_practical_exam']}, "
            f"Last Working Day {r['last_working_day']}, University Theory Exam {r['univ_theory_exam']}."
        )
    return "\n".join(lines)


def extract_calendar_for_query(query, docs_dir="data/docs"):
    """Match relevant calendar rows for a query by semester and program year keywords."""
    if not CALENDAR_TRIGGER_RE.search(query or ""):
        return [], ""
    rows = load_calendar_rows(docs_dir)
    if not rows:
        return [], ""

    q_low = (query or "").lower()
    sem_hits = set(re.findall(r"\bsem(?:ester)?\s*([1-4])\b", q_low))
    filtered = [r for r in rows if not sem_hits or r["sem"] in sem_hits]

    if re.search(r"\bi\s*year\b|\bfirst\s*year\b", q_low) and not re.search(r"\bii\b|\biii\b", q_low):
        year_filtered = [r for r in filtered if r["year"] == "1"]
        if year_filtered:
            filtered = year_filtered
    elif re.search(r"\bii\b|\biii\b|second\s*year|third\s*year", q_low):
        year_filtered = [r for r in filtered if r["year"] != "1"]
        if year_filtered:
            filtered = year_filtered

    return filtered, format_calendar_summary(filtered)
