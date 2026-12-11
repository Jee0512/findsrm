"""Draft candidate golden questions per chunk into data/golden_draft.jsonl and validate
that every evidence string actually exists in data/docs/.

Usage:
    python -m src.make_golden                     # draft to data/golden_draft.jsonl & validate
    python -m src.make_golden --validate data/golden.jsonl
"""
import argparse
import json
import os
import re
import sys

from .ingest import build_chunks, load_docs_with_meta
from .text import content_tokens, sentences


def _norm(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def _extract_facts(sentence):
    nums = re.findall(r"\b\d+(?:\.\d+)?(?:\s*(?:percent|%|weeks|days|semesters|credits|points|marks|attempts))?\b", sentence.lower())
    if nums:
        return list(dict.fromkeys(nums[:3]))
    toks = [t for t in content_tokens(sentence) if len(t) > 4]
    return toks[:2]


def _draft_offline(chunk):
    body = chunk.text.split(": ", 1)[-1]
    sents = sentences(body)
    if not sents:
        return None
    sent = sents[0]
    words = sent.split()
    snippet = " ".join(words[:10]).rstrip(".,;:")
    topic_hint = chunk.topic or chunk.title or chunk.doc
    question = f"According to {chunk.title or chunk.doc}, what is the rule regarding {' '.join(content_tokens(sent)[:5])}?"
    return {
        "question": question,
        "answerable": True,
        "doc": chunk.doc,
        "evidence": snippet,
        "facts": _extract_facts(sent),
        "category": topic_hint,
    }


def _draft_llm(chunk):
    import anthropic

    prompt = (
        "Given ONLY this document chunk from SRMIST public docs, draft ONE factual question "
        "that can be answered directly from it. Return strict JSON with keys: "
        "question, answerable (true), doc, evidence (exact substring from chunk), "
        "facts (list of short required fact strings), category.\n\n"
        f"doc={chunk.doc}\ntopic={chunk.topic}\nchunk={chunk.text}"
    )
    msg = anthropic.Anthropic().messages.create(
        model=os.getenv("RAG_MODEL", "claude-haiku-4-5"),
        max_tokens=250,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    item = json.loads(m.group(0))
    item["doc"] = chunk.doc
    item.setdefault("answerable", True)
    item.setdefault("category", chunk.topic or "General")
    return item


def draft_candidates(docs_dir="data/docs", out_path="data/golden_draft.jsonl", use_llm=False):
    chunks = build_chunks(docs_dir, strategy="paragraph")
    drafts = []
    for chunk in chunks:
        item = _draft_llm(chunk) if use_llm else _draft_offline(chunk)
        if item:
            drafts.append(item)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for row in drafts:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return drafts


def validate_golden(jsonl_path, docs_dir="data/docs"):
    docs = load_docs_with_meta(docs_dir)
    norm_docs = {name: _norm(body) for name, (_, body) in docs.items()}

    with open(jsonl_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    errors = []
    n_ans = n_multi = n_un = 0
    categories = {}
    required_keys = ("question", "answerable", "doc", "evidence", "facts", "category")

    for idx, row in enumerate(rows, 1):
        missing = [k for k in required_keys if k not in row]
        if missing:
            errors.append(f"Line {idx}: missing keys {missing}")
            continue

        cat = row.get("category") or "missing"
        categories[cat] = categories.get(cat, 0) + 1

        if row["answerable"]:
            n_ans += 1
            if row.get("multi_fact"):
                n_multi += 1
            doc = row.get("doc")
            if not doc or doc not in norm_docs:
                errors.append(f"Line {idx}: doc {doc!r} not found in {docs_dir}")
                continue
            ev = _norm(row.get("evidence", ""))
            if not ev:
                errors.append(f"Line {idx}: empty evidence on answerable question")
            elif ev not in norm_docs[doc]:
                errors.append(f"Line {idx}: evidence {row['evidence']!r} not found in {doc}")
            for extra_ev in row.get("evidences", []):
                target_docs = row.get("docs") or [doc]
                if not any(_norm(extra_ev) in norm_docs.get(td, "") for td in target_docs):
                    errors.append(f"Line {idx}: multi-fact evidence {extra_ev!r} not found in {target_docs}")
        else:
            n_un += 1

    summary = {
        "file": jsonl_path,
        "total": len(rows),
        "answerable": n_ans,
        "multi_fact": n_multi,
        "unanswerable": n_un,
        "categories": categories,
        "errors": errors,
    }
    return summary


def main():
    ap = argparse.ArgumentParser(description="Draft golden questions and validate evidence against docs.")
    ap.add_argument("--docs-dir", default="data/docs")
    ap.add_argument("--out", default="data/golden_draft.jsonl")
    ap.add_argument("--validate", default="", help="Validate an existing JSONL file instead of drafting")
    ap.add_argument("--offline", action="store_true", help="Force offline deterministic drafting")
    args = ap.parse_args()

    if args.validate:
        res = validate_golden(args.validate, args.docs_dir)
    else:
        use_llm = bool(os.getenv("ANTHROPIC_API_KEY") and not os.getenv("RAG_OFFLINE") and not args.offline)
        drafts = draft_candidates(args.docs_dir, args.out, use_llm=use_llm)
        mode = "LLM" if use_llm else "offline-extractive"
        print(f"Drafted {len(drafts)} candidate questions ({mode}) -> {args.out}")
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
    print("Validation PASSED: 100% of evidence strings verified in docs.")


if __name__ == "__main__":
    main()
