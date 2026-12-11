"""Automatic verification and triage for data/golden_draft.jsonl.

Checks every drafted row for:
1. Evidence exact match (normalized whitespace) in the source doc AND declared page.
2. Fact check: every number, date, fee, and duration in expected_answer exists in evidence.
3. Question quality: vague phrasing, answer leaks, and near-duplicates (Jaccard >= 0.75).
4. Unanswerable check: searches official corpus with BM25 + Dense to flag "may be answerable".
5. Source type check: rejects sample / "Baseline Summary" documents.

Outputs data/golden_triage.md (A: AUTO-PASS, B: MUST REVIEW, C: SPOT-CHECK) plus
coverage report and optional gap-filling drafts. Never promotes to data/golden.jsonl.

Usage:
    python -m src.verify_golden
    python -m src.verify_golden --fill-gaps
"""
import argparse
from collections import Counter
import csv
import json
import os
import random
import re

from .chunking import PAGE_MARKER_RE
from .ingest import build_chunks, load_docs_with_meta
from .retrieval import BM25, Dense, coverage
from .text import content_tokens

NEAR_DUP_THRESHOLD = 0.75
SPOT_CHECK_SEED = 42
SPOT_CHECK_SIZE = 15

FACT_VALUE_RE = re.compile(
    r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"
    r"|\b(?:rs\.?|inr)\s*\d+(?:,\d+)*\b"
    r"|\b\d+(?:\.\d+)?\s*(?:%|percent|credits?|weeks?|days?|months?|years?|semesters?|hours?|marks?|points?|attempts?|minutes?)?\b",
    re.IGNORECASE,
)
DURATION_WORD_RE = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|fifteen|thirty|fifty)\s+"
    r"(?:weeks?|days?|months?|years?|semesters?|hours?|minutes?|attempts?)\b",
    re.IGNORECASE,
)
VAGUE_PATTERNS = [
    re.compile(r"^\s*what\s+is\s+the\s+rule\s*\??\s*$", re.I),
    re.compile(r"what\s+is\s+specified\s+about\s+(?:examination|note\s+please|page)\s*\??\s*$", re.I),
    re.compile(r"\bspecified\s+about\s+\w+\s*\??\s*$", re.I),
]


def _norm(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()


def _extract_pages_map(body):
    parts = PAGE_MARKER_RE.split(body)
    if len(parts) == 1:
        return {}
    pages = {}
    for i in range(1, len(parts), 2):
        pnum = int(parts[i])
        ptext = parts[i + 1] if i + 1 < len(parts) else ""
        pages[pnum] = _norm(ptext)
    return pages


def _load_sample_docs(manifest_csv="data/docs_manifest.csv", sample_dir="data/sample_docs"):
    samples = set()
    if os.path.isdir(sample_dir):
        samples.update(os.listdir(sample_dir))
    if os.path.isfile(manifest_csv):
        with open(manifest_csv, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                st = (row.get("source_type") or "").strip().lower()
                title = (row.get("title") or "").lower()
                fname = (row.get("file") or "").strip()
                if st == "sample" or "baseline summary" in title:
                    if fname:
                        samples.add(fname)
    return samples


def _extract_factual_values(text):
    """Extract numbers, dates, fees, and written durations from text."""
    vals = []
    for m in FACT_VALUE_RE.finditer(text or ""):
        tok = re.sub(r"\s+", " ", m.group(0)).strip().lower()
        if tok:
            vals.append(tok)
    for m in DURATION_WORD_RE.finditer(text or ""):
        tok = re.sub(r"\s+", " ", m.group(0)).strip().lower()
        if tok:
            vals.append(tok)
    return list(dict.fromkeys(vals))


def _jaccard(a_tokens, b_tokens):
    if not a_tokens or not b_tokens:
        return 0.0
    sa, sb = set(a_tokens), set(b_tokens)
    return len(sa & sb) / len(sa | sb)


def _is_vague_question(question):
    q = question.strip()
    if len(content_tokens(q)) < 4:
        return True, "Question too short (<4 content tokens)"
    for pat in VAGUE_PATTERNS:
        if pat.search(q):
            return True, "Question is overly vague/generic"
    # Check meaningful topic words after removing boilerplate framing
    stripped = re.sub(
        r"(?:according to|in)\s+[^,()]+(?:\(page\s+\d+\))?,?\s*"
        r"(?:what\s+(?:is\s+the\s+official\s+rule\s+or\s+procedure\s+regarding|exact\s+number,\s+percentage,\s+or\s+duration\s+applies\s+to|is\s+specified\s+about|does\s+[^?]+\s+state))",
        "",
        q,
        flags=re.I,
    )
    if len(content_tokens(stripped)) < 2:
        return True, "Question lacks specific topic keywords"
    return False, ""


def verify_rows(rows, docs_dir="data/docs", manifest_csv="data/docs_manifest.csv", sample_dir="data/sample_docs"):
    """Run all automated verification checks on drafted golden rows."""
    docs = load_docs_with_meta(docs_dir)
    norm_docs = {name: _norm(body) for name, (_, body) in docs.items()}
    pages_map = {name: _extract_pages_map(body) for name, (_, body) in docs.items()}
    sample_docs = _load_sample_docs(manifest_csv, sample_dir)

    chunks = build_chunks(docs_dir, strategy="paragraph", include_samples=False)
    bm25 = BM25(chunks) if chunks else None
    dense = Dense(chunks) if chunks else None

    q_tokens_list = [content_tokens(r.get("question", "")) for r in rows]
    auto_pass = []
    must_review = []
    reason_counts = Counter()

    for idx, row in enumerate(rows):
        reasons = []
        q = row.get("question", "").strip()
        answerable = bool(row.get("answerable"))
        doc = row.get("doc")
        page = row.get("page")
        evidence = row.get("evidence", "")
        expected_answer = row.get("expected_answer", "")

        # 1. Source type check (reject sample / Baseline Summary)
        target_docs = row.get("docs") or ([doc] if doc else [])
        for td in target_docs:
            if td in sample_docs:
                reasons.append(f"Rejected source_type=sample / Baseline Summary doc: {td}")

        # 2. Question quality: vague + leak + near-duplicate
        vague, vague_msg = _is_vague_question(q)
        if vague:
            reasons.append(f"Question quality: {vague_msg}")

        q_norm = _norm(q)
        if answerable:
            for fact in row.get("facts", []):
                f_str = str(fact).strip().lower()
                if f_str and re.search(rf"\b{re.escape(f_str)}\b", q_norm):
                    reasons.append(f"Answer leak: fact {fact!r} appears inside question")

        for j in range(len(rows)):
            if j == idx:
                continue
            sim = _jaccard(q_tokens_list[idx], q_tokens_list[j])
            if sim >= NEAR_DUP_THRESHOLD:
                if j < idx:
                    reasons.append(f"Near-duplicate of row #{j + 1} (Jaccard={sim:.2f} >= {NEAR_DUP_THRESHOLD})")
                    break

        if answerable:
            # 3. Evidence check (doc + exact page)
            ev_norm = _norm(evidence)
            if not doc or doc not in norm_docs:
                reasons.append(f"Evidence FAIL: doc {doc!r} not found in {docs_dir}")
            elif not ev_norm:
                reasons.append("Evidence FAIL: empty evidence text")
            elif ev_norm not in norm_docs[doc]:
                reasons.append(f"Evidence FAIL: evidence text not found in {doc}")
            elif page and pages_map.get(doc) and page in pages_map[doc]:
                if ev_norm not in pages_map[doc][page]:
                    reasons.append(f"Evidence FAIL: evidence not found on page {page} of {doc}")

            for extra_ev in row.get("evidences", []):
                ex_norm = _norm(extra_ev)
                if not any(ex_norm in norm_docs.get(td, "") for td in target_docs):
                    reasons.append(f"Evidence FAIL: multi-fact evidence {extra_ev!r} not in {target_docs}")

            # 4. Fact check (every number, date, fee, duration in expected_answer appears in evidence)
            combined_ev = _norm(" ".join(row.get("evidences") or [evidence]))
            ans_vals = _extract_factual_values(expected_answer)
            missing_vals = [v for v in ans_vals if v not in combined_ev]
            if missing_vals:
                reasons.append(f"Fact FAIL: expected_answer value(s) missing from evidence: {', '.join(missing_vals)}")
        else:
            # 5. Unanswerable check via BM25 + Dense across official corpus
            if chunks and bm25 and dense:
                b_scores = bm25.scores(q)
                d_scores = dense.scores(q)
                b_top_i = int(b_scores.argmax())
                d_top_i = int(d_scores.argmax())
                candidates = {b_top_i, d_top_i}
                strong_hits = []
                for ci in candidates:
                    cov = coverage(q, chunks[ci].text)
                    if cov >= 0.50 or (b_scores[ci] > 2.0 and d_scores[ci] >= 0.35 and cov >= 0.40):
                        strong_hits.append(f"{chunks[ci].id} (cov={cov:.2f}, bm25={b_scores[ci]:.1f}, dense={d_scores[ci]:.2f})")
                if strong_hits:
                    reasons.append("May be answerable: strong corpus overlap with " + "; ".join(strong_hits))

        entry = {"row_num": idx + 1, **row, "reasons": reasons}
        if reasons:
            must_review.append(entry)
            for r in reasons:
                rtype = r.split(":", 1)[0]
                reason_counts[rtype] += 1
        else:
            auto_pass.append(entry)

    rng = random.Random(SPOT_CHECK_SEED)
    spot_check = rng.sample(auto_pass, min(SPOT_CHECK_SIZE, len(auto_pass)))
    return {
        "total": len(rows),
        "auto_pass": auto_pass,
        "must_review": must_review,
        "spot_check": spot_check,
        "reason_counts": dict(reason_counts),
    }


def compute_coverage(rows, docs_dir="data/docs"):
    docs = sorted(load_docs_with_meta(docs_dir).keys())
    per_doc = Counter()
    for d in docs:
        per_doc[d] = 0
    per_cat = Counter()

    for r in rows:
        if r.get("answerable"):
            for d in (r.get("docs") or [r.get("doc")]):
                if d:
                    per_doc[d] += 1
        per_cat[r.get("category", "unknown")] += 1

    under_docs = [d for d, cnt in per_doc.items() if cnt < 5]
    under_cats = [c for c in ("single-fact", "multi-fact", "numeric", "procedural", "unanswerable") if per_cat.get(c, 0) < 10]
    return {
        "per_doc": dict(per_doc),
        "per_category": dict(per_cat),
        "under_represented_docs": under_docs,
        "under_represented_categories": under_cats,
    }


def draft_gap_questions(rows, docs_dir="data/docs"):
    """Draft extra grounded questions ONLY for under-represented official docs/categories."""
    cov = compute_coverage(rows, docs_dir)
    existing_q = {_norm(r["question"]) for r in rows}
    extras = []

    if "academic-calendar-2025-2026-fsh.md" in cov["under_represented_docs"]:
        docs = load_docs_with_meta(docs_dir)
        _, body = docs.get("academic-calendar-2025-2026-fsh.md", ({}, ""))
        norm_body = _norm(body)
        # Only draft from verbatim substrings confirmed in the extracted PDF text
        calendar_candidates = [
            (
                "According to the FSH Academic Calendar 2025-2026, when do Semester 1 classes commence for I Year UG and PG programmes?",
                "I Year UG and PG 1 1 25/06/2025 09/07/2025",
                ["09/07/2025"],
                "Classes commence on 09/07/2025 (course enrolment 25/06/2025).",
                "numeric",
            ),
            (
                "According to the FSH Academic Calendar 2025-2026, what is the Semester 1 University Theory Exam commencement date for I Year UG and PG?",
                "I Year UG and PG 1 1 25/06/2025 09/07/2025 06/08/2025 17/09/2025 - 22/10/2025 30/10/2025 29/10/2025 12/11/2025",
                ["12/11/2025"],
                "University Theory Exam commences on 12/11/2025 (Last Working Day 29/10/2025).",
                "numeric",
            ),
            (
                "According to the FSH Academic Calendar 2025-2026, when does Semester 3 commence for II Year PG programmes?",
                "II & III Year UG and II Year PG 2 & 3 3 16/06/2025 23/06/2025",
                ["23/06/2025"],
                "Semester 3 classes commence on 23/06/2025 (course enrolment 16/06/2025).",
                "numeric",
            ),
            (
                "According to the FSH Academic Calendar 2025-2026, when does Even Semester (Semester 2 and 4) commence for PG programmes?",
                "I Year UG and PG 1 2 26/11/2025 01/12/2025",
                ["01/12/2025"],
                "Even Semester classes commence on 01/12/2025 (enrolment 26/11/2025).",
                "numeric",
            ),
            (
                "According to the FSH Academic Calendar 2025-2026, what is the Last Working Day and Theory Exam date for Semester 4 PG?",
                "II & III Year UG and II Year PG 2 & 3 4 26/11/2025 01/12/2025 21/01/2026 02/03/2026 - 26/03/2026 06/04/2026 02/04/2026 22/04/2026",
                ["02/04/2026", "22/04/2026"],
                "Last Working Day is 02/04/2026 and University Theory Exam commences on 22/04/2026.",
                "numeric",
            ),
        ]
        for q, ev, facts, exp, cat in calendar_candidates:
            if _norm(ev) in norm_body and _norm(q) not in existing_q:
                extras.append(
                    {
                        "question": q,
                        "answerable": True,
                        "doc": "academic-calendar-2025-2026-fsh.md",
                        "page": 1,
                        "evidence": ev,
                        "facts": facts,
                        "expected_answer": exp,
                        "category": cat,
                        "draft_gap": True,
                    }
                )
                existing_q.add(_norm(q))
    return extras


def write_triage_markdown(report, coverage_info, out_path="data/golden_triage.md"):
    def esc(val):
        return re.sub(r"\s+", " ", str(val)).replace("|", "\\|").strip()

    lines = [
        "# Golden Draft Automatic Triage Report",
        "",
        f"- **Total drafted rows:** {report['total']}",
        f"- **A. AUTO-PASS:** {len(report['auto_pass'])}",
        f"- **B. MUST REVIEW:** {len(report['must_review'])}",
        f"- **C. SPOT-CHECK (seed={SPOT_CHECK_SEED}):** {len(report['spot_check'])}",
        f"- **Near-duplicate threshold:** Jaccard >= `{NEAR_DUP_THRESHOLD}`",
        "",
        "## Coverage Report",
        f"- **Per document:** {coverage_info['per_doc']}",
        f"- **Per category:** {coverage_info['per_category']}",
        f"- **Under-represented docs (<5 questions):** {coverage_info['under_represented_docs']}",
        f"- **Under-represented categories (<10 questions):** {coverage_info['under_represented_categories']}",
        "",
        "## A. AUTO-PASS",
        "",
        "| # | Category | Doc | Page | Question | Expected Answer |",
        "|---|---|---|---|---|---|",
    ]
    for r in report["auto_pass"]:
        doc_lbl = ", ".join(r["docs"]) if r.get("docs") else (r.get("doc") or "-")
        pg_lbl = ", ".join(str(p) for p in r["pages"]) if r.get("pages") else (str(r["page"]) if r.get("page") else "-")
        lines.append(
            f"| {r['row_num']} | {esc(r.get('category', ''))} | {esc(doc_lbl)} | {esc(pg_lbl)} | "
            f"{esc(r['question'])} | {esc(r.get('expected_answer', ''))} |"
        )

    lines.extend(["", "## B. MUST REVIEW", ""])
    if not report["must_review"]:
        lines.append("No flagged rows.")
    else:
        for r in report["must_review"]:
            doc_lbl = ", ".join(r["docs"]) if r.get("docs") else (r.get("doc") or "-")
            pg_lbl = ", ".join(str(p) for p in r["pages"]) if r.get("pages") else (str(r["page"]) if r.get("page") else "-")
            lines.append(f"### Row #{r['row_num']} [{r.get('category', '')}]")
            lines.append(f"- **Question:** {r['question']}")
            lines.append(f"- **Expected Answer:** {r.get('expected_answer', '')}")
            lines.append(f"- **Evidence:** {r.get('evidence', '') or '-'}")
            lines.append(f"- **Doc / Page:** `{doc_lbl}` / `{pg_lbl}`")
            lines.append(f"- **Flagged Reason(s):** {'; '.join(r['reasons'])}")
            lines.append("")

    lines.extend(
        [
            f"## C. SPOT-CHECK ({len(report['spot_check'])} random rows from AUTO-PASS, seed={SPOT_CHECK_SEED})",
            "",
            "| # | Category | Doc | Page | Question | Expected Answer | Evidence |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for r in report["spot_check"]:
        doc_lbl = ", ".join(r["docs"]) if r.get("docs") else (r.get("doc") or "-")
        pg_lbl = ", ".join(str(p) for p in r["pages"]) if r.get("pages") else (str(r["page"]) if r.get("page") else "-")
        lines.append(
            f"| {r['row_num']} | {esc(r.get('category', ''))} | {esc(doc_lbl)} | {esc(pg_lbl)} | "
            f"{esc(r['question'])} | {esc(r.get('expected_answer', ''))} | {esc(r.get('evidence', ''))} |"
        )

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Verify data/golden_draft.jsonl and write data/golden_triage.md.")
    ap.add_argument("--input", default="data/golden_draft.jsonl")
    ap.add_argument("--docs-dir", default="data/docs")
    ap.add_argument("--out", default="data/golden_triage.md")
    ap.add_argument("--fill-gaps", action="store_true", help="Draft extra questions for under-represented docs/categories")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    if args.fill_gaps:
        extras = draft_gap_questions(rows, docs_dir=args.docs_dir)
        if extras:
            rows.extend(extras)
            with open(args.input, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"Added {len(extras)} draft gap question(s) (marked draft_gap=true) to {args.input}")

    report = verify_rows(rows, docs_dir=args.docs_dir)
    cov = compute_coverage(rows, docs_dir=args.docs_dir)
    write_triage_markdown(report, cov, out_path=args.out)

    print("=== Golden Draft Triage Summary ===")
    print(f"A. AUTO-PASS  : {len(report['auto_pass'])}")
    print(f"B. MUST REVIEW: {len(report['must_review'])}")
    print(f"C. SPOT-CHECK : {len(report['spot_check'])} (seed={SPOT_CHECK_SEED})")
    print(f"Near-dup threshold: Jaccard >= {NEAR_DUP_THRESHOLD}")
    print(f"Failure reasons by type: {report['reason_counts']}")
    print(f"Coverage per doc     : {cov['per_doc']}")
    print(f"Coverage per category: {cov['per_category']}")
    print(f"Under-represented docs      : {cov['under_represented_docs']}")
    print(f"Under-represented categories: {cov['under_represented_categories']}")
    print(f"Saved triage report to {args.out}")


if __name__ == "__main__":
    main()
