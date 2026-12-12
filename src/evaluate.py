"""Eval harness: runs experiments over the golden set, computes retrieval, citation,
faithfulness, abstention, latency, and token/cost metrics, and writes results.json & results.md.

Usage:  python -m src.evaluate                                  (full grid on data/golden.jsonl)
        python -m src.evaluate --golden data/golden_draft.jsonl (eval on draft set)
        python -m src.evaluate --quick                          (default config only)"""
import argparse
import json
import os
import re
import time
from datetime import datetime, timezone

os.environ.setdefault("RAG_OFFLINE", "1")  # deterministic offline generator unless removed

from .generate import verify_citations_contain_evidence
from .pipeline import DEFAULT, RAG
from .stats import compute_experiment_cis, extract_metric_series, format_ci, paired_bootstrap_test
from .text import content_tokens

EXPERIMENTS = [
    ("baseline: fixed + bm25", dict(chunking="fixed", retriever="bm25", rerank=False)),
    ("+ paragraph chunking", dict(chunking="paragraph", retriever="bm25", rerank=False)),
    ("+ dense only", dict(chunking="paragraph", retriever="dense", rerank=False)),
    ("+ hybrid (RRF)", dict(chunking="paragraph", retriever="hybrid", rerank=False)),
    ("+ reranker (final)", dict(chunking="paragraph", retriever="hybrid", rerank=True)),
]


def _norm(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()


def load_golden(path="data/golden.jsonl"):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def faithfulness(answer, ctx):
    """Share of answer content words that appear in the retrieved context."""
    clean_ans = re.sub(r"\[\d+\]", "", str(answer))
    a = content_tokens(clean_ans)
    c = set(content_tokens(" ".join(x.text for x in ctx)))
    return sum(t in c for t in a) / len(a) if a else 1.0


def _required_evidences(g):
    if g.get("evidences"):
        return [_norm(e) for e in g["evidences"] if e]
    if g.get("evidence"):
        return [_norm(g["evidence"])]
    return []


def _required_docs(g):
    if g.get("docs"):
        return set(g["docs"])
    if g.get("doc"):
        return {g["doc"]}
    return set()


def _citation_ok(g, out):
    """Does the cited source contain the golden evidence AND match its shown evidence span?"""
    if out["abstained"] or not out["context"]:
        return False
    reqs = _required_evidences(g)
    req_docs = _required_docs(g)
    citations = out.get("citations") or []
    by_id = {c.id: c for c in out["context"]}
    if citations:
        if not verify_citations_contain_evidence(citations, out["context"]):
            return False
        cited = [by_id[c["chunk_id"]] for c in citations if c.get("chunk_id") in by_id]
    else:
        cited = out["context"]
    for ev in reqs:
        if not any(ev in _norm(c.text) and (not req_docs or c.doc in req_docs) for c in cited):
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
            missing = [f for f in g["facts"] if str(f).lower() not in out["answer"].lower()]
            reason = f"Missing fact(s) in answer: {', '.join(missing)}"
        else:
            return None
        q_type = g.get("category") or ("multi-fact" if g.get("multi_fact") else "single-fact")
    else:
        if out["abstained"]:
            return None
        reason = "Hallucination (failed to abstain on unanswerable question)"
        q_type = g.get("category") or "unanswerable"

    return {
        "question": g["question"],
        "type": q_type,
        "reason": reason,
        "retrieved_chunks": retrieved_ids,
        "top_chunk_preview": top_snippet,
        "answer": out["answer"],
    }


def _percentile(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def run(cfg, golden, include_samples=False):
    rag = RAG(include_samples=include_samples, **cfg)
    k = rag.cfg["top_k"]
    hits = rr = corr = cite_ok_cnt = faith = n_ans = 0
    shown_valid_cnt = shown_checked_cnt = 0
    abst_ok = halluc = n_un = 0
    total_tokens = 0
    total_cost_usd = 0.0
    latencies = []
    failures = []
    per_question = []
    t0 = time.time()

    for g in golden:
        q_t0 = time.perf_counter()
        out = rag.ask(g["question"])
        q_ms = round((time.perf_counter() - q_t0) * 1000, 2)
        latencies.append(q_ms)

        q_tokens = int(out.get("tokens", 0))
        q_cost = float(out.get("cost_usd", 0.0))
        total_tokens += q_tokens
        total_cost_usd += q_cost

        cited_ids = [s["chunk_id"] for s in out.get("sources", [])] if isinstance(out.get("sources"), list) and out.get("sources") and isinstance(out["sources"][0], dict) else list(out.get("sources", []))

        if g["answerable"]:
            n_ans += 1
            ctx = out.get("retrieved_context") if out.get("retrieved_context") is not None else rag.retrieve(g["question"], k)
            reqs = _required_evidences(g)
            hit_all = all(any(ev in _norm(c.text) for c in ctx) for ev in reqs)
            primary = reqs[0] if reqs else ""
            ranks = [i for i, c in enumerate(ctx) if primary in _norm(c.text)]
            rr_val = 1 / (ranks[0] + 1) if ranks else 0.0
            hits += int(hit_all)
            rr += rr_val

            facts_ok = all(str(f).lower() in out["answer"].lower() for f in g["facts"])
            ans_ok = (not out["abstained"]) and facts_ok
            corr += int(ans_ok)
            cited_ok = _citation_ok(g, out)
            cite_ok_cnt += int(cited_ok)
            if not out["abstained"] and out.get("citations"):
                shown_checked_cnt += 1
                shown_valid_cnt += int(verify_citations_contain_evidence(out["citations"], out["context"]))
            faith_val = faithfulness(out["answer"], out["context"]) if not out["abstained"] else 0.0
            faith += faith_val

            fail = _diagnose_failure(g, out, ctx, hit_all, cited_ok, facts_ok)
            if fail:
                failures.append(fail)

            per_question.append(
                {
                    "question": g["question"],
                    "category": g.get("category", "single-fact"),
                    "answerable": True,
                    "expected_doc": g.get("doc"),
                    "expected_page": g.get("page"),
                    "expected_evidence": g.get("evidence", ""),
                    "abstained": out["abstained"],
                    "predicted_answer": out["answer"],
                    "retrieved_chunks": [c.id for c in ctx],
                    "cited_sources": cited_ids,
                    "recall_hit": bool(hit_all),
                    "reciprocal_rank": round(rr_val, 4),
                    "answer_ok": bool(ans_ok),
                    "citation_ok": bool(cited_ok),
                    "faithfulness": round(faith_val, 4),
                    "latency_ms": q_ms,
                    "tokens": q_tokens,
                    "cost_usd": round(q_cost, 6),
                    "passed": fail is None,
                    "failure_reason": fail["reason"] if fail else None,
                }
            )
        else:
            n_un += 1
            abst = bool(out["abstained"])
            abst_ok += int(abst)
            halluc += int(not abst)
            fail = _diagnose_failure(g, out, out["context"], True, True, True)
            if fail:
                failures.append(fail)

            per_question.append(
                {
                    "question": g["question"],
                    "category": g.get("category", "unanswerable"),
                    "answerable": False,
                    "expected_doc": None,
                    "expected_page": None,
                    "expected_evidence": "",
                    "abstained": abst,
                    "predicted_answer": out["answer"],
                    "retrieved_chunks": [c.id for c in out["context"]],
                    "cited_sources": cited_ids,
                    "recall_hit": None,
                    "reciprocal_rank": None,
                    "answer_ok": abst,
                    "citation_ok": None,
                    "faithfulness": None,
                    "latency_ms": q_ms,
                    "tokens": q_tokens,
                    "cost_usd": round(q_cost, 6),
                    "passed": fail is None,
                    "failure_reason": fail["reason"] if fail else None,
                }
            )

    sorted_lat = sorted(latencies)
    metrics = dict(
        recall_at_k=hits / n_ans if n_ans else 0.0,
        mrr=rr / n_ans if n_ans else 0.0,
        answer_acc=corr / n_ans if n_ans else 0.0,
        citation_acc=cite_ok_cnt / n_ans if n_ans else 0.0,
        shown_citation_valid_rate=shown_valid_cnt / shown_checked_cnt if shown_checked_cnt else 1.0,
        faithfulness=faith / n_ans if n_ans else 0.0,
        abstain_acc=abst_ok / n_un if n_un else 0.0,
        hallucination=halluc / n_un if n_un else 0.0,
        ms_per_q=1000 * (time.time() - t0) / len(golden) if golden else 0.0,
        p50_ms=_percentile(sorted_lat, 50),
        p95_ms=_percentile(sorted_lat, 95),
        tokens=total_tokens,
        cost_usd=round(total_cost_usd, 6),
    )
    return metrics, failures, per_question


def table(rows):
    cols = [
        "recall_at_k",
        "mrr",
        "answer_acc",
        "citation_acc",
        "faithfulness",
        "abstain_acc",
        "hallucination",
        "ms_per_q",
        "tokens",
        "cost_usd",
    ]
    head = "| experiment | " + " | ".join(cols) + " |\n|" + "---|" * (len(cols) + 1)
    lines = [head]
    for name, m in rows:
        vals = []
        for c in cols:
            if c == "ms_per_q":
                vals.append(f"{m[c]:.1f}")
            elif c == "tokens":
                vals.append(f"{int(m[c])}")
            elif c == "cost_usd":
                vals.append(f"${m[c]:.4f}")
            else:
                vals.append(f"{m[c]:.2f}")
        lines.append(f"| {name} | " + " | ".join(vals) + " |")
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


def eval_batch_accuracy(rag, batch_cases):
    """Measure how often batch-aware retrieval picks the right regulation or asks for batch."""
    correct = 0
    per_case = []
    for case in batch_cases:
        out = rag.ask(
            case["question"],
            batch=case.get("batch"),
            require_batch_when_specific=True,
        )
        if case.get("expect_needs_batch"):
            ok = bool(out.get("needs_batch"))
            got_reg = None
        else:
            srcs = out.get("sources") or []
            got_reg = srcs[0].get("regulation_year") if srcs else None
            got_doc = srcs[0].get("doc") if srcs else None
            fact = case.get("expected_fact")
            ok = (
                not out.get("needs_batch")
                and not out.get("abstained")
                and got_reg == case.get("expected_regulation_year")
                and (not case.get("expected_doc") or got_doc == case.get("expected_doc"))
                and (not fact or str(fact).lower() in out.get("answer", "").lower())
            )
        correct += int(ok)
        per_case.append(
            {
                "question": case["question"],
                "batch": case.get("batch"),
                "expected_regulation_year": case.get("expected_regulation_year"),
                "got_regulation_year": got_reg,
                "needs_batch": out.get("needs_batch"),
                "passed": ok,
            }
        )
    total = len(batch_cases)
    return {
        "total": total,
        "correct": correct,
        "regulation_accuracy": round(correct / total, 4) if total else 0.0,
        "per_case": per_case,
    }


def paired_suite_comparisons(named_per_q, metrics=("answer_acc", "recall_at_k", "citation_acc", "abstain_acc"), n_resamples=2000, seed=0):
    """Run paired bootstrap comparisons across consecutive experiment stages."""
    comps = []
    for i in range(len(named_per_q) - 1):
        name_a, pq_a = named_per_q[i]
        name_b, pq_b = named_per_q[i + 1]
        for m in metrics:
            sa = extract_metric_series(pq_a, m)
            sb = extract_metric_series(pq_b, m)
            res = paired_bootstrap_test(sa, sb, n_resamples=n_resamples, seed=seed + i)
            comps.append({"from": name_a, "to": name_b, "metric": m, **res})
    return comps


def format_ci_table(named_cis):
    cols = ("recall_at_k", "mrr", "answer_acc", "citation_acc", "abstain_acc", "hallucination")
    head = "| experiment | " + " | ".join(f"{c} (95% CI)" for c in cols) + " |\n|" + "---|" * (len(cols) + 1)
    lines = [head]
    for name, cis in named_cis:
        cells = [format_ci(cis[c]) for c in cols]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def format_comparisons_markdown(comps):
    lines = [
        "| Comparison | Metric | n | Delta (B - A) | 95% Paired CI | p-value | Significant? | Note |",
        "|---|---|---:|---:|---|---:|---|---|",
    ]
    for c in comps:
        sig_txt = "**Yes**" if c["significant"] else "No"
        lines.append(
            f"| {c['from']} -> {c['to']} | {c['metric']} | {c['n_pairs']} | "
            f"{c['delta']:+.3f} | [{c['ci_low']:+.3f}, {c['ci_high']:+.3f}] | {c['p_value']:.4f} | {sig_txt} | {c['note']} |"
        )
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--golden", default="data/golden.jsonl")
    ap.add_argument("--include-samples", action="store_true", help="Include fictional data/sample_docs/ (dev testing only)")
    a = ap.parse_args()
    golden = load_golden(a.golden)
    exps = [("default config", {})] if a.quick else EXPERIMENTS

    rows = []
    named_cis = []
    named_per_q = []
    last_failures = []
    last_per_q = []
    last_name = ""
    for n, c in exps:
        metrics, failures, per_q = run({**DEFAULT, **c}, golden, include_samples=a.include_samples)
        rows.append((n, metrics))
        named_cis.append((n, compute_experiment_cis(per_q)))
        named_per_q.append((n, per_q))
        last_failures = failures
        last_per_q = per_q
        last_name = n

    comps = paired_suite_comparisons(named_per_q) if len(named_per_q) >= 2 else []

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    md_table = table(rows)
    ci_md = format_ci_table(named_cis)
    comp_md = format_comparisons_markdown(comps) if comps else "_Single experiment (--quick); no paired comparisons._"
    failure_md = format_failure_report(last_failures, last_name)

    n_ans = sum(1 for g in golden if g["answerable"])
    n_multi = sum(1 for g in golden if g.get("multi_fact") or g.get("category") == "multi-fact")
    n_un = sum(1 for g in golden if not g["answerable"])
    power_note = (
        f"_Statistical Power Note: Answerable metrics are paired over `n={n_ans}` questions and abstention/hallucination "
        f"metrics over `n={n_un}` unanswerable questions. Differences smaller than ~8–10% on `n={n_ans}` or ~25% on `n={n_un}` "
        f"commonly have 95% paired CIs overlapping zero and are honestly reported as NOT statistically significant._"
    )
    summary_line = (
        f"_Last updated: {timestamp} | Golden set: `{a.golden}` ({len(golden)} questions: "
        f"{n_ans} answerable incl. {n_multi} multi-fact, {n_un} unanswerable) | "
        f"include_samples={a.include_samples}_"
    )

    full_md = (
        f"# FindSRM Evaluation Results\n\n{summary_line}\n\n{md_table}\n\n"
        f"## Metrics with 95% Bootstrap Confidence Intervals\n\n{ci_md}\n\n"
        f"## Paired Bootstrap Significance Tests\n\n{power_note}\n\n{comp_md}\n\n"
        f"{failure_md}\n"
    )
    print(summary_line)
    print()
    print(md_table)
    print()
    print(comp_md)

    os.makedirs("results", exist_ok=True)
    with open("results/results.md", "w", encoding="utf-8") as f:
        f.write(full_md)
    with open("results/results.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": timestamp,
                "golden_file": a.golden,
                "include_samples": a.include_samples,
                "golden_counts": {
                    "total": len(golden),
                    "answerable": n_ans,
                    "multi_fact": n_multi,
                    "unanswerable": n_un,
                },
                "experiments": rows,
                "experiment_cis": dict(named_cis),
                "paired_comparisons": comps,
                "power_note": power_note,
                "final_experiment": last_name,
                "final_failures": last_failures,
                "per_question": last_per_q,
            },
            f,
            indent=2,
        )
    print("\nSaved to results/results.md and results/results.json")


if __name__ == "__main__":
    main()
