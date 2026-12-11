"""Eval harness: runs experiments over the golden set, computes citation accuracy,
and prints a results table plus a failure report.

Usage:  python -m src.evaluate          (full experiment grid)
        python -m src.evaluate --quick  (only the default config)"""
import argparse
import json
import os
import time
from datetime import datetime, timezone

os.environ.setdefault("RAG_OFFLINE", "1")  # deterministic offline generator unless removed

from .pipeline import DEFAULT, RAG
from .text import content_tokens

EXPERIMENTS = [
    ("baseline: fixed + bm25", dict(chunking="fixed", retriever="bm25", rerank=False)),
    ("+ paragraph chunking", dict(chunking="paragraph", retriever="bm25", rerank=False)),
    ("+ dense only", dict(chunking="paragraph", retriever="dense", rerank=False)),
    ("+ hybrid (RRF)", dict(chunking="paragraph", retriever="hybrid", rerank=False)),
    ("+ reranker (final)", dict(chunking="paragraph", retriever="hybrid", rerank=True)),
]


def load_golden(path="data/golden.jsonl"):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def faithfulness(answer, ctx):
    """Share of answer content words that appear in the retrieved context."""
    a = content_tokens(answer)
    c = set(content_tokens(" ".join(x.text for x in ctx)))
    return sum(t in c for t in a) / len(a) if a else 1.0


def _required_evidences(g):
    if g.get("evidences"):
        return [e.lower() for e in g["evidences"] if e]
    if g.get("evidence"):
        return [g["evidence"].lower()]
    return []


def _required_docs(g):
    if g.get("docs"):
        return set(g["docs"])
    if g.get("doc"):
        return {g["doc"]}
    return set()


def _citation_ok(g, out):
    """Does the cited source list actually contain the required evidence(s)?"""
    if out["abstained"] or not out["context"]:
        return False
    reqs = _required_evidences(g)
    req_docs = _required_docs(g)
    cited = out["context"]
    for ev in reqs:
        if not any(ev in c.text.lower() and (not req_docs or c.doc in req_docs) for c in cited):
            return False
    return True


def _diagnose_failure(g, out, ctx_k, hit_all, cited_ok, facts_ok):
    retrieved_ids = [c.id for c in ctx_k]
    top_snippet = ctx_k[0].text[:140].replace("\n", " ") + ("..." if len(ctx_k[0].text) > 140 else "") if ctx_k else ""
    if g["answerable"]:
        if out["abstained"]:
            reason = "False abstention (abstained on answerable question)"
        elif not hit_all:
            reason = f"Retrieval miss (expected evidence not in top-{len(ctx_k)})"
        elif not cited_ok:
            reason = "Citation miss (cited source does not contain evidence)"
        elif not facts_ok:
            missing = [f for f in g["facts"] if f.lower() not in out["answer"].lower()]
            reason = f"Missing fact(s) in answer: {', '.join(missing)}"
        else:
            return None
        q_type = "multi-fact" if g.get("multi_fact") else "single-fact"
    else:
        if out["abstained"]:
            return None
        reason = "Hallucination (failed to abstain on unanswerable question)"
        q_type = "unanswerable"

    return {
        "question": g["question"],
        "type": q_type,
        "reason": reason,
        "retrieved_chunks": retrieved_ids,
        "top_chunk_preview": top_snippet,
        "answer": out["answer"],
    }


def run(cfg, golden, include_samples=False):
    rag = RAG(include_samples=include_samples, **cfg)
    k = rag.cfg["top_k"]
    hits = rr = corr = cite_ok_cnt = faith = n_ans = 0
    abst_ok = halluc = n_un = 0
    failures = []
    t0 = time.time()

    for g in golden:
        out = rag.ask(g["question"])
        if g["answerable"]:
            n_ans += 1
            ctx = rag.retrieve(g["question"], k)
            reqs = _required_evidences(g)
            hit_all = all(any(ev in c.text.lower() for c in ctx) for ev in reqs)
            primary = reqs[0] if reqs else ""
            ranks = [i for i, c in enumerate(ctx) if primary in c.text.lower()]
            hits += int(hit_all)
            rr += 1 / (ranks[0] + 1) if ranks else 0

            facts_ok = all(f.lower() in out["answer"].lower() for f in g["facts"])
            corr += int((not out["abstained"]) and facts_ok)
            cited_ok = _citation_ok(g, out)
            cite_ok_cnt += int(cited_ok)
            faith += faithfulness(out["answer"], out["context"]) if not out["abstained"] else 0

            fail = _diagnose_failure(g, out, ctx, hit_all, cited_ok, facts_ok)
            if fail:
                failures.append(fail)
        else:
            n_un += 1
            abst_ok += int(out["abstained"])
            halluc += int(not out["abstained"])
            fail = _diagnose_failure(g, out, out["context"], True, True, True)
            if fail:
                failures.append(fail)

    metrics = dict(
        recall_at_k=hits / n_ans if n_ans else 0.0,
        mrr=rr / n_ans if n_ans else 0.0,
        answer_acc=corr / n_ans if n_ans else 0.0,
        citation_acc=cite_ok_cnt / n_ans if n_ans else 0.0,
        faithfulness=faith / n_ans if n_ans else 0.0,
        abstain_acc=abst_ok / n_un if n_un else 0.0,
        hallucination=halluc / n_un if n_un else 0.0,
        ms_per_q=1000 * (time.time() - t0) / len(golden) if golden else 0.0,
    )
    return metrics, failures


def table(rows):
    cols = ["recall_at_k", "mrr", "answer_acc", "citation_acc", "faithfulness", "abstain_acc", "hallucination", "ms_per_q"]
    head = "| experiment | " + " | ".join(cols) + " |\n|" + "---|" * (len(cols) + 1)
    lines = [head]
    for name, m in rows:
        lines.append(
            f"| {name} | "
            + " | ".join(f"{m[c]:.2f}" if c != "ms_per_q" else f"{m[c]:.1f}" for c in cols)
            + " |"
        )
    return "\n".join(lines)


def format_failure_report(failures, exp_name):
    lines = [f"## Failure Report ({exp_name}) — {len(failures)} failed"]
    if not failures:
        lines.append("All golden questions passed.")
        return "\n".join(lines)
    for idx, f in enumerate(failures, 1):
        chunks = ", ".join(f["retrieved_chunks"]) if f["retrieved_chunks"] else "none"
        lines.append(
            f"{idx}. **[{f['type']}]** {f['question']}\n"
            f"   - **Reason:** {f['reason']}\n"
            f"   - **Retrieved:** `{chunks}` — {f['top_chunk_preview']}\n"
            f"   - **Answer:** {f['answer']}"
        )
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--golden", default="data/golden.jsonl")
    ap.add_argument("--include-samples", action="store_true", help="Include fictional data/sample_docs/ (for dev testing only)")
    a = ap.parse_args()
    golden = load_golden(a.golden)
    exps = [("default config", {})] if a.quick else EXPERIMENTS

    rows = []
    last_failures = []
    last_name = ""
    for n, c in exps:
        metrics, failures = run({**DEFAULT, **c}, golden, include_samples=a.include_samples)
        rows.append((n, metrics))
        last_failures = failures
        last_name = n

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    md_table = table(rows)
    failure_md = format_failure_report(last_failures, last_name)

    n_ans = sum(1 for g in golden if g["answerable"])
    n_multi = sum(1 for g in golden if g.get("multi_fact"))
    n_un = sum(1 for g in golden if not g["answerable"])
    summary_line = f"_Last updated: {timestamp} | Golden set: {len(golden)} questions ({n_ans} answerable incl. {n_multi} multi-fact, {n_un} unanswerable)_"

    full_md = f"# FindSRM Evaluation Results\n\n{summary_line}\n\n{md_table}\n\n{failure_md}\n"
    print(summary_line)
    print()
    print(md_table)
    print()
    print(failure_md)

    os.makedirs("results", exist_ok=True)
    with open("results/results.md", "w", encoding="utf-8") as f:
        f.write(full_md)
    with open("results/results.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": timestamp,
                "golden_counts": {"total": len(golden), "answerable": n_ans, "multi_fact": n_multi, "unanswerable": n_un},
                "experiments": rows,
                "final_failures": last_failures,
            },
            f,
            indent=2,
        )
    print("\nSaved to results/results.md")


if __name__ == "__main__":
    main()
