"""Tier 2 Item 9: Structured table extraction on already-downloaded SRMIST documents.

Extracts tables from the local ingested Markdown representations of already-downloaded
SRMIST PDFs (reusing parse_fsh_calendar cleanly without fabricating any rows) and
evaluates extraction accuracy against a hand-checkable reference sample.

Usage:
    python -m src.table_extract
"""
import argparse
from datetime import datetime, timezone
import json
import os
import re

from .calendar_parser import load_calendar_rows
from .ingest import load_docs_with_meta
from .stats import bootstrap_ci


def _split_pages(body):
    pages = {}
    parts = re.split(r"<!--\s*page:\s*(\d+)\s*-->", body or "")
    for idx in range(1, len(parts), 2):
        pnum = int(parts[idx])
        pages[pnum] = parts[idx + 1].strip()
    return pages


def extract_cla_weightages(mca_body):
    pages = _split_pages(mca_body)
    text = pages.get(24, "")
    seen = {}
    for comp, pct in re.findall(r"\b(CLA-[1-4])\s*\((\d+%)\)", text):
        seen.setdefault(comp, {"component": comp, "weightage": pct, "page": 24})
    return list(seen.values())


def extract_exam_robes(exam_body):
    pages = _split_pages(exam_body)
    text = pages.get(38, "")
    rows = []
    # Split cleanly at each "Faculty of <Name>" header
    pattern = re.compile(
        r"(Faculty\s+of\s+[A-Za-z]+)?\s*(UG|PG)\s+([A-Za-z][A-Za-z\s]+?)(?=(?:\s+(?:Faculty\s+of|UG|PG)\b|$))"
    )
    current_faculty = "General / Engineering & Science"
    for fac, deg, robe in pattern.findall(text):
        if fac:
            current_faculty = re.sub(r"\s+", " ", fac).strip()
        rows.append(
            {
                "faculty": current_faculty,
                "degree": deg.strip(),
                "robe": re.sub(r"\s+", " ", robe).strip(),
                "page": 38,
            }
        )
    return rows


MALPRACTICE_PUNISHMENT_RE = re.compile(
    r"(?:"
    r"Material\s*\(s\)\s*relevant\s+to\s+the\s+examinations:.*?(?=Helping\s+others|$)"
    r"|(?:1\.\s+(?:All\s+examinations|The\s+particular\s+examination).*?(?:on\s+case\s+to\s+case\s+basis\.|Debarred\s+for\s+(?:one|three)\s+years?(?:\s*\([^)]+\))?\.|session\s+will\s+be\s+cancelled\.))"
    r"|(?:(?:Particular\s+[Ss]ubject|All\s+examinations\s+taken\s+up\s+in\s+the\s+session)\s+will\s+be\s+cancelled\.)"
    r")",
    re.DOTALL,
)


def extract_exam_malpractices(exam_body):
    pages = _split_pages(exam_body)
    rows = []
    for pnum in (41, 42):
        text = pages.get(pnum, "")
        text = re.sub(r"^ANNEXURE\s*[–-]\s*II\s*Malpractices\s+and\s+Punishments:\s*", "", text)
        text = re.sub(r"^Nature\s+of\s+Malpractices\s+Punishments\s*", "", text).strip()
        cursor = 0
        for m in MALPRACTICE_PUNISHMENT_RE.finditer(text):
            nature = re.sub(r"\s+", " ", text[cursor : m.start()]).strip()
            punish = re.sub(r"\s+", " ", m.group(0)).strip()
            cursor = m.end()
            if nature and punish:
                rows.append({"nature": nature, "punishment": punish, "page": pnum})
    return rows


def extract_all_tables(docs_dir="data/docs"):
    """Extract all structured tables present in local ingested official documents."""
    docs = load_docs_with_meta(docs_dir)
    mca_body = docs.get("mca_pg_regulations.md", ({}, ""))[1]
    exam_body = docs.get("examination-policy.md", ({}, ""))[1]
    return {
        "fsh_calendar": load_calendar_rows(docs_dir),
        "mca_cla_weightages": extract_cla_weightages(mca_body),
        "exam_robes": extract_exam_robes(exam_body),
        "exam_malpractices": extract_exam_malpractices(exam_body),
    }


def _row_matches(row, match_spec=None, match_contains=None):
    for k, v in (match_spec or {}).items():
        if str(row.get(k, "")).strip() != str(v).strip():
            return False
    for k, sub in (match_contains or {}).items():
        if str(sub).lower() not in str(row.get(k, "")).lower():
            return False
    return True


def evaluate_table_extraction(
    docs_dir="data/docs",
    gt_path="tests/fixtures/table_sample_gt.json",
    raw_docs_dir="data/raw_docs",
):
    """Score extracted table cells against hand-verified ground truth samples."""
    tables = extract_all_tables(docs_dir=docs_dir)
    with open(gt_path, encoding="utf-8") as f:
        gt = json.load(f)

    row_hits = []
    cell_hits = []
    sample_details = []
    for sample in gt.get("samples", []):
        tname = sample["table"]
        rows = tables.get(tname, [])
        matched_rows = [
            r
            for r in rows
            if _row_matches(
                r,
                match_spec=sample.get("match"),
                match_contains=sample.get("match_contains"),
            )
        ]
        found_row = matched_rows[0] if matched_rows else {}

        sample_cell_ok = []
        for k, exp_v in (sample.get("expected_cells") or {}).items():
            ok = str(found_row.get(k, "")).strip() == str(exp_v).strip()
            sample_cell_ok.append(int(ok))
            cell_hits.append(int(ok))
        for k, sub_v in (sample.get("expected_cells_contains") or {}).items():
            ok = str(sub_v).lower() in str(found_row.get(k, "")).lower()
            sample_cell_ok.append(int(ok))
            cell_hits.append(int(ok))

        all_ok = bool(sample_cell_ok) and all(sample_cell_ok)
        row_hits.append(int(all_ok))
        sample_details.append(
            {
                "table": tname,
                "matched": bool(matched_rows),
                "all_cells_correct": all_ok,
                "cells_correct": sum(sample_cell_ok),
                "cells_total": len(sample_cell_ok),
            }
        )

    downloaded_pdfs = (
        sorted(f for f in os.listdir(raw_docs_dir) if f.lower().endswith(".pdf"))
        if raw_docs_dir and os.path.isdir(raw_docs_dir)
        else []
    )
    return {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "downloaded_pdfs_scanned": downloaded_pdfs,
        "tables_detected": list(tables.keys()),
        "row_counts_by_table": {k: len(v) for k, v in tables.items()},
        "total_samples": len(row_hits),
        "total_cells": len(cell_hits),
        "row_accuracy": round(sum(row_hits) / len(row_hits), 4) if row_hits else 0.0,
        "row_accuracy_ci": bootstrap_ci(row_hits, seed=42),
        "cell_accuracy": round(sum(cell_hits) / len(cell_hits), 4) if cell_hits else 0.0,
        "cell_accuracy_ci": bootstrap_ci(cell_hits, seed=43),
        "sample_details": sample_details,
        "tables": tables,
    }


def write_table_reports(out_dir="results", docs_dir="data/docs", gt_path="tests/fixtures/table_sample_gt.json"):
    """Run table extraction evaluation and write results/table_extraction.{json,md}."""
    report = evaluate_table_extraction(docs_dir=docs_dir, gt_path=gt_path)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "table_extraction.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    lines = [
        "# FindSRM Structured Table Extraction Report",
        "",
        f"_Generated: {report['updated_at']}_",
        "",
        f"- **Downloaded PDFs scope:** {', '.join(report['downloaded_pdfs_scanned']) or 'Ingested Markdown only (no raw_docs in CI)'}",
        f"- **Row Accuracy (n={report['total_samples']} hand-checked rows):** {report['row_accuracy']:.2f} "
        f"[{report['row_accuracy_ci']['low']:.2f}, {report['row_accuracy_ci']['high']:.2f}]",
        f"- **Cell Accuracy (n={report['total_cells']} hand-checked cells):** {report['cell_accuracy']:.2f} "
        f"[{report['cell_accuracy_ci']['low']:.2f}, {report['cell_accuracy_ci']['high']:.2f}]",
        "",
        "| Table | Extracted Rows | Source Document |",
        "|---|---:|---|",
        f"| `fsh_calendar` | {report['row_counts_by_table']['fsh_calendar']} | `academic-calendar-2025-2026-fsh.md` (p.1) |",
        f"| `mca_cla_weightages` | {report['row_counts_by_table']['mca_cla_weightages']} | `mca_pg_regulations.md` (p.24) |",
        f"| `exam_robes` | {report['row_counts_by_table']['exam_robes']} | `examination-policy.md` (p.38) |",
        f"| `exam_malpractices` | {report['row_counts_by_table']['exam_malpractices']} | `examination-policy.md` (p.41-42) |",
        "",
    ]
    with open(os.path.join(out_dir, "table_extraction.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return report


def main():
    ap = argparse.ArgumentParser(description="Extract and evaluate tables from already-downloaded SRMIST docs.")
    ap.add_argument("--docs-dir", default="data/docs")
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()
    rep = write_table_reports(out_dir=args.out_dir, docs_dir=args.docs_dir)
    print(
        f"Saved table extraction report: rows={rep['row_counts_by_table']}, "
        f"row_acc={rep['row_accuracy']:.4f}, cell_acc={rep['cell_accuracy']:.4f}"
    )


if __name__ == "__main__":
    main()
