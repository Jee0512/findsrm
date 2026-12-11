"""Draft candidate golden questions from official documents only into data/golden_draft.jsonl
plus a side-by-side human review table in data/golden_review.md, and validate evidence,
duplicates, and answer leakage.

Usage:
    python -m src.make_golden
    python -m src.make_golden --validate data/golden.jsonl
"""
import argparse
import json
import os
import re
import sys

from .chunking import PAGE_MARKER_RE
from .generate import is_toc_or_noise, strip_chunk_prefix
from .ingest import build_chunks, load_docs_with_meta
from .text import content_tokens, sentences

VALID_CATEGORIES = {"single-fact", "multi-fact", "numeric", "procedural", "unanswerable", "ambiguous"}

NUMERIC_FACT_RE = re.compile(
    r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|thirty|fifty)\s*"
    r"(?:%|percent|credits?|weeks?|days?|months?|years?|semesters?|hours?|marks?|points?|attempts?|times?|minutes?)\b"
    r"|\b(?:rs\.?|inr)\s*\d+(?:,\d+)*\b",
    re.IGNORECASE,
)
REG_CLAUSE_RE = re.compile(r"\b(R\.?\s*\d+(?:\.\d+)*)\s+([^:.]{3,55}):")

OUT_OF_SCOPE_CANDIDATES = [
    ("What is the hostel curfew in-time for first year students?", "unanswerable"),
    ("What is the cafeteria menu on Fridays?", "unanswerable"),
    ("When does the central library close on Sundays?", "unanswerable"),
    ("What is the highest salary package offered by Google at SRMIST?", "unanswerable"),
    ("Who is the current Vice Chancellor of SRMIST by name?", "unanswerable"),
    ("How do I apply for a student visa to study abroad?", "unanswerable"),
    ("What is the shuttle bus schedule from Tambaram to Kattankulathur?", "unanswerable"),
    ("How much is the annual campus gymnasium membership fee?", "unanswerable"),
    ("What is the daily overdue book fine at the central library?", "unanswerable"),
    ("What is the dress code for the annual convocation ceremony?", "unanswerable"),
    ("How do I reset my campus Wi-Fi login password?", "unanswerable"),
    ("Which banks provide education loans inside the campus?", "unanswerable"),
    ("What is the parking fee for two-wheelers inside campus?", "unanswerable"),
    ("When is the cultural fest Milan scheduled this year?", "unanswerable"),
    ("What is the annual AC 2-sharing hostel room rent in Kattankulathur?", "unanswerable"),
]


def _norm(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def _extract_pages_map(body):
    """Return {page_num: normalized_page_text} for <!-- page: N --> annotated docs."""
    parts = PAGE_MARKER_RE.split(body)
    if len(parts) == 1:
        return {}
    out = {}
    for i in range(1, len(parts), 2):
        pnum = int(parts[i])
        ptext = parts[i + 1] if i + 1 < len(parts) else ""
        out[pnum] = _norm(ptext)
    return out


def _pick_informative_sentence(chunk):
    body = strip_chunk_prefix(chunk, chunking="paragraph")
    cands = []
    for s in sentences(body):
        s_clean = re.sub(r"\s+", " ", s).strip()
        if len(s_clean) < 35 or len(s_clean) > 360 or is_toc_or_noise(s_clean):
            continue
        # Prefer sentences with concrete numbers/rules
        num_hits = len(NUMERIC_FACT_RE.findall(s_clean))
        rule_hits = sum(w in s_clean.lower() for w in ("must", "shall", "minimum", "maximum", "permitted", "eligible", "required", "within", "fee"))
        cands.append((num_hits * 3 + rule_hits, s_clean))
    if not cands:
        return None
    cands.sort(key=lambda x: -x[0])
    return cands[0][1]


def _extract_facts_and_category(sent, title=""):
    title_toks = set(content_tokens(title))
    nums = [re.sub(r"\s+", " ", m.group(0).strip()) for m in NUMERIC_FACT_RE.finditer(sent)]
    if nums:
        facts = []
        for n in nums[:2]:
            toks = re.findall(r"\d+(?:\.\d+)?|[a-z]+", n.lower())
            if toks:
                facts.append(toks[0])
        facts = [f for f in dict.fromkeys(facts) if f not in title_toks]
        if facts:
            return facts, "numeric"

    low = sent.lower()
    skip_words = title_toks | {"student", "students", "course", "courses", "srmist", "university", "examination", "examinations", "ordinance", "regulations", "semester", "candidate"}
    toks = [t for t in content_tokens(sent) if len(t) > 5 and t not in skip_words]
    facts = list(dict.fromkeys(toks[-2:])) or [t for t in dict.fromkeys(content_tokens(sent)) if t not in skip_words][:2]
    if any(w in low for w in ("shall", "must", "apply", "submit", "register", "permitted", "procedure", "appeal", "within")):
        return facts, "procedural"
    return facts, "single-fact"


def _build_non_leaking_question(chunk, sent, facts, category):
    """Build a candidate question that does NOT leak any required fact tokens."""
    fact_lows = {f.lower() for f in facts}
    clause = REG_CLAUSE_RE.search(sent)
    title = chunk.title or chunk.doc

    # Extract safe descriptive words from the sentence that do NOT overlap facts
    safe_words = [
        w for w in content_tokens(sent)
        if w not in fact_lows
        and not any(f in w or w in f for f in fact_lows)
        and not w.isdigit()
        and len(w) > 3
    ]
    topic_phrase = " ".join(safe_words[:6])

    if clause:
        code, heading = clause.group(1), clause.group(2).strip()
        heading_safe = " ".join(w for w in heading.split() if w.lower() not in fact_lows and not w.isdigit())
        if category == "numeric":
            return f"According to {code} ({heading_safe}) in {title}, what numeric requirement or limit applies?"
        if category == "procedural":
            return f"What rule or procedure is specified in {code} ({heading_safe}) in {title}?"
        return f"What does {code} ({heading_safe}) in {title} state?"

    if category == "numeric":
        return f"In {title} (page {chunk.page}), what exact number, percentage, or duration applies to {topic_phrase}?"
    if category == "procedural":
        return f"In {title} (page {chunk.page}), what is the official rule or procedure regarding {topic_phrase}?"
    return f"According to {title} (page {chunk.page}), what is specified about {topic_phrase}?"


def _draft_offline_single(chunk):
    sent = _pick_informative_sentence(chunk)
    if not sent:
        return None
    facts, category = _extract_facts_and_category(sent, title=chunk.title or chunk.doc)
    if not facts:
        return None
    question = _build_non_leaking_question(chunk, sent, facts, category)
    q_low = _norm(question)
    if any(re.search(rf"\b{re.escape(str(f).lower())}\b", q_low) for f in facts):
        return None
    return {
        "question": question,
        "answerable": True,
        "doc": chunk.doc,
        "page": chunk.page,
        "evidence": sent,
        "facts": facts,
        "expected_answer": sent,
        "category": category,
    }


def _draft_offline_multifact(single_items, target=10):
    """Pair single-fact items into multi-fact candidate questions."""
    multi = []
    # Pair items from different pages of the docs
    used = set()
    n = len(single_items)
    step = max(2, n // (target + 1))
    i = 0
    while len(multi) < target and i + 1 < n:
        a = single_items[i]
        b = single_items[(i + step) % n]
        if a["doc"] == b["doc"] and a["page"] == b["page"]:
            i += 1
            continue
        key = (a["doc"], a["page"], b["doc"], b["page"])
        if key in used:
            i += 1
            continue
        used.add(key)

        combined_facts = list(dict.fromkeys(a["facts"] + b["facts"]))
        q_a = a["question"].rstrip("?")
        q_b = b["question"][0].lower() + b["question"][1:]
        question = f"{q_a}, and {q_b}"
        # Skip if any fact accidentally leaked into the combined question
        q_low = question.lower()
        if any(re.search(rf"\b{re.escape(f.lower())}\b", q_low) for f in combined_facts):
            i += 1
            continue

        multi.append(
            {
                "question": question,
                "answerable": True,
                "multi_fact": True,
                "doc": a["doc"],
                "docs": list(dict.fromkeys([a["doc"], b["doc"]])),
                "page": a["page"],
                "pages": [a["page"], b["page"]],
                "evidence": a["evidence"],
                "evidences": [a["evidence"], b["evidence"]],
                "facts": combined_facts,
                "expected_answer": f"{a['expected_answer']} | {b['expected_answer']}",
                "category": "multi-fact",
            }
        )
        i += 2
    return multi


def _draft_llm(chunk):
    import anthropic

    prompt = (
        "Given ONLY this official SRMIST chunk, draft ONE factual question answerable strictly from it. "
        "Do NOT include the answer or numeric value inside the question. Return strict JSON with keys: "
        "question, answerable (true), doc, page, evidence (exact substring from chunk), "
        "facts (list of short required strings), expected_answer, category "
        "(one of: single-fact, numeric, procedural).\n\n"
        f"doc={chunk.doc}\npage={chunk.page}\nchunk={chunk.text}"
    )
    msg = anthropic.Anthropic().messages.create(
        model=os.getenv("RAG_MODEL", "claude-haiku-4-5"),
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    item = json.loads(m.group(0))
    item["doc"] = chunk.doc
    item["page"] = chunk.page
    item.setdefault("answerable", True)
    if item.get("category") not in VALID_CATEGORIES:
        item["category"] = "single-fact"
    return item


def write_review_markdown(rows, review_path="data/golden_review.md"):
    """Write a side-by-side table so a human reviewer can verify every question against the source."""
    def esc(val):
        return re.sub(r"\s+", " ", str(val)).replace("|", "\\|").strip()

    lines = [
        "# Golden Set Review Table (Draft)",
        "",
        "Verify each question's **Expected Answer** and **Exact Evidence Sentence** against the listed **Document** and **Page** before promoting to `data/golden.jsonl`.",
        "",
        "| # | Category | Question | Expected Answer (Draft) | Exact Evidence Sentence | Document | Page |",
        "|---|---|---|---|---|---|---|",
    ]
    for idx, r in enumerate(rows, 1):
        doc_label = ", ".join(r["docs"]) if r.get("docs") else (r.get("doc") or "-")
        page_label = ", ".join(str(p) for p in r["pages"]) if r.get("pages") else (str(r["page"]) if r.get("page") else "-")
        exp_ans = r.get("expected_answer") or ("I don't know (out of scope)" if not r["answerable"] else "")
        ev_text = " / ".join(r["evidences"]) if r.get("evidences") else (r.get("evidence") or "-")
        lines.append(
            f"| {idx} | {esc(r.get('category', ''))} | {esc(r['question'])} | "
            f"{esc(exp_ans)} | {esc(ev_text)} | {esc(doc_label)} | {esc(page_label)} |"
        )

    os.makedirs(os.path.dirname(review_path) or ".", exist_ok=True)
    with open(review_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def draft_candidates(docs_dir="data/docs", out_path="data/golden_draft.jsonl", review_path="data/golden_review.md", use_llm=False):
    # Strictly exclude sample_docs from golden drafting
    chunks = [
        c
        for c in build_chunks(docs_dir, strategy="paragraph", include_samples=False)
        if getattr(c, "source_type", "official") == "official" and not is_toc_or_noise(c.text)
    ]

    singles = []
    seen_q = set()
    for chunk in chunks:
        item = _draft_llm(chunk) if use_llm else _draft_offline_single(chunk)
        if not item:
            continue
        q_norm = _norm(item["question"])
        if q_norm in seen_q:
            continue
        seen_q.add(q_norm)
        singles.append(item)

    multis = _draft_offline_multifact(singles, target=10)
    unanswerables = [
        {
            "question": q,
            "answerable": False,
            "doc": None,
            "page": None,
            "evidence": "",
            "facts": [],
            "expected_answer": "I don't know. The public documents do not cover this.",
            "category": cat,
        }
        for q, cat in OUT_OF_SCOPE_CANDIDATES
    ]

    drafts = singles + multis + unanswerables
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for row in drafts:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    if review_path:
        write_review_markdown(drafts, review_path=review_path)
    return drafts


def validate_golden(jsonl_path, docs_dir="data/docs"):
    docs = load_docs_with_meta(docs_dir)
    norm_docs = {name: _norm(body) for name, (_, body) in docs.items()}
    pages_map = {name: _extract_pages_map(body) for name, (_, body) in docs.items()}

    with open(jsonl_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    errors = []
    seen_questions = {}
    n_ans = n_multi = n_un = 0
    categories = {}
    required_keys = ("question", "answerable", "doc", "page", "evidence", "facts", "category")

    for idx, row in enumerate(rows, 1):
        missing = [k for k in required_keys if k not in row]
        if missing:
            errors.append(f"Line {idx}: missing keys {missing}")
            continue

        q_norm = _norm(row["question"])
        if q_norm in seen_questions:
            errors.append(f"Line {idx}: duplicate question (first seen on line {seen_questions[q_norm]})")
        else:
            seen_questions[q_norm] = idx

        cat = row.get("category") or "missing"
        categories[cat] = categories.get(cat, 0) + 1
        if cat not in VALID_CATEGORIES:
            errors.append(f"Line {idx}: invalid category {cat!r}")

        if row["answerable"]:
            n_ans += 1
            if row.get("multi_fact") or cat == "multi-fact":
                n_multi += 1

            # Check for leaked answers in the question
            for fact in row.get("facts", []):
                f_str = str(fact).strip().lower()
                if f_str and re.search(rf"\b{re.escape(f_str)}\b", q_norm):
                    errors.append(f"Line {idx}: answer fact {fact!r} leaked in question {row['question']!r}")

            doc = row.get("doc")
            if not doc or doc not in norm_docs:
                errors.append(f"Line {idx}: doc {doc!r} not found in {docs_dir}")
                continue
            ev = _norm(row.get("evidence", ""))
            if not ev:
                errors.append(f"Line {idx}: empty evidence on answerable question")
            elif ev not in norm_docs[doc]:
                errors.append(f"Line {idx}: evidence {row['evidence']!r} not found in {doc}")
            elif row.get("page") and pages_map.get(doc) and row["page"] in pages_map[doc]:
                if ev not in pages_map[doc][row["page"]]:
                    errors.append(f"Line {idx}: evidence not found on declared page {row['page']} of {doc}")

            for extra_ev in row.get("evidences", []):
                target_docs = row.get("docs") or [doc]
                if not any(_norm(extra_ev) in norm_docs.get(td, "") for td in target_docs):
                    errors.append(f"Line {idx}: multi-fact evidence {extra_ev!r} not found in {target_docs}")
        else:
            n_un += 1

    return {
        "file": jsonl_path,
        "total": len(rows),
        "answerable": n_ans,
        "multi_fact": n_multi,
        "unanswerable": n_un,
        "categories": categories,
        "errors": errors,
    }


def main():
    ap = argparse.ArgumentParser(description="Draft golden questions from official docs and validate evidence.")
    ap.add_argument("--docs-dir", default="data/docs")
    ap.add_argument("--out", default="data/golden_draft.jsonl")
    ap.add_argument("--review", default="data/golden_review.md")
    ap.add_argument("--validate", default="", help="Validate an existing JSONL file instead of drafting")
    ap.add_argument("--offline", action="store_true", help="Force offline deterministic drafting")
    args = ap.parse_args()

    if args.validate:
        res = validate_golden(args.validate, args.docs_dir)
    else:
        use_llm = bool(os.getenv("ANTHROPIC_API_KEY") and not os.getenv("RAG_OFFLINE") and not args.offline)
        drafts = draft_candidates(args.docs_dir, args.out, review_path=args.review, use_llm=use_llm)
        mode = "LLM" if use_llm else "offline-extractive"
        print(f"Drafted {len(drafts)} candidate questions ({mode}) -> {args.out}")
        print(f"Side-by-side review table -> {args.review}")
        res = validate_golden(args.out, args.docs_dir)

    print(
        f"Validated {res['file']}: {res['total']} total "
        f"({res['answerable']} answerable, {res['multi_fact']} multi-fact, {res['unanswerable']} unanswerable)"
    )
    print(f"Categories: {res['categories']}")
    if res["errors"]:
        print(f"FAILED with {len(res['errors'])} error(s):")
        for err in res["errors"]:
            print(f"  - {err}")
        sys.exit(1)
    print("Validation PASSED: 100% of evidence strings verified in official docs (no duplicates, no leaked facts).")


if __name__ == "__main__":
    main()
