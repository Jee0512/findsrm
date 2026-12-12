"""LLM-as-judge (1-5 faithfulness & relevance rubric), no-RAG baseline runner,
and agreement comparison against word-overlap proxy and human hand scores.

Usage:
    python -m src.judge                     # prints status (NOT YET RUN if LLM_PROVIDER=none)
    python -m src.judge --compare-human data/human_scores_15.csv
"""
import argparse
import csv
import json
import math
import os
import re

from .evaluate import faithfulness as word_overlap_faithfulness, load_golden
from .generate import no_rag_answer
from .llm import LLMClient

RUBRIC_SYSTEM = (
    "You are a strict academic QA evaluator. Score the assistant's answer on a 1-5 integer scale "
    "using ONLY the provided context passages.\n"
    "Faithfulness rubric:\n"
    "1 = Fabricated or contradicts context\n"
    "2 = Mostly unsupported claims\n"
    "3 = Partially supported, some unsupported details\n"
    "4 = Supported with minor omissions\n"
    "5 = Every claim directly grounded in context\n"
    "Answer relevance rubric:\n"
    "1 = Off-topic or unhelpful\n"
    "2 = Mentions topic but misses question\n"
    "3 = Partially answers question\n"
    "4 = Clear answer with minor extra text\n"
    "5 = Complete, direct, accurate answer\n"
    'Return strict JSON only: {"faithfulness": <1-5>, "relevance": <1-5>, "rationale": "<short reason>"}'
)


def parse_judge_json(raw_text):
    m = re.search(r"\{.*\}", raw_text or "", re.DOTALL)
    if not m:
        raise ValueError(f"Judge output did not contain JSON: {raw_text!r}")
    data = json.loads(m.group(0))
    faith = max(1, min(5, int(data["faithfulness"])))
    rel = max(1, min(5, int(data["relevance"])))
    return {"faithfulness": faith, "relevance": rel, "rationale": str(data.get("rationale", "")).strip()}


def judge_answer(question, answer, ctx, client=None):
    """Score a single answer with the 1-5 rubric using LLMClient."""
    llm = client or LLMClient()
    ctx_str = "\n\n".join(f"[{i + 1}] {c.text}" for i, c in enumerate(ctx)) if ctx else "(no context retrieved)"
    user = f"Question: {question}\n\nContext:\n{ctx_str}\n\nAssistant Answer: {answer}"
    resp = llm.generate(RUBRIC_SYSTEM, user, max_tokens=180, purpose="llm_judge")
    parsed = parse_judge_json(resp.text)
    return {
        **parsed,
        "tokens": resp.total_tokens,
        "cost_usd": resp.cost_usd,
        "dry_run": resp.dry_run,
    }


def pearson_r(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (den_x * den_y) if den_x > 0 and den_y > 0 else 0.0


def _ranks(vals):
    indexed = sorted(enumerate(vals), key=lambda x: x[1])
    out = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[indexed[k][0]] = avg_rank
        i = j + 1
    return out


def spearman_rho(xs, ys):
    if len(xs) < 2:
        return 0.0
    return pearson_r(_ranks(xs), _ranks(ys))


def compare_scores(judge_rows, human_csv="data/human_scores_15.csv"):
    """Compare LLM-judge scores against word-overlap proxy and human hand scores."""
    overlap_vals = [float(r["overlap_faithfulness"]) for r in judge_rows if "overlap_faithfulness" in r]
    judge_faith = [float(r["judge_faithfulness"]) for r in judge_rows if "overlap_faithfulness" in r]

    human_map = {}
    if human_csv and os.path.isfile(human_csv):
        with open(human_csv, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                hf = (row.get("human_faithfulness_1_to_5") or "").strip()
                hr = (row.get("human_relevance_1_to_5") or "").strip()
                if hf and hr:
                    human_map[row["question"].strip()] = (float(hf), float(hr))

    paired_jf, paired_hf = [], []
    paired_jr, paired_hr = [], []
    for r in judge_rows:
        q = r["question"].strip()
        if q in human_map:
            hf, hr = human_map[q]
            paired_jf.append(float(r["judge_faithfulness"]))
            paired_hf.append(hf)
            paired_jr.append(float(r["judge_relevance"]))
            paired_hr.append(hr)

    return {
        "n_judge": len(judge_rows),
        "judge_vs_overlap_pearson_r": round(pearson_r(judge_faith, overlap_vals), 4) if len(overlap_vals) >= 2 else None,
        "judge_vs_overlap_spearman_rho": round(spearman_rho(judge_faith, overlap_vals), 4) if len(overlap_vals) >= 2 else None,
        "n_human_paired": len(paired_hf),
        "judge_vs_human_faith_pearson_r": round(pearson_r(paired_jf, paired_hf), 4) if len(paired_hf) >= 2 else None,
        "judge_vs_human_rel_pearson_r": round(pearson_r(paired_jr, paired_hr), 4) if len(paired_hr) >= 2 else None,
        "judge_vs_human_faith_within_1": (
            round(sum(abs(a - b) <= 1.0 for a, b in zip(paired_jf, paired_hf)) / len(paired_hf), 4)
            if paired_hf
            else None
        ),
    }


def run_no_rag_baseline(golden, client=None):
    """Run no-retrieval LLM baseline if LLMClient is enabled; otherwise return NOT YET RUN."""
    llm = client or LLMClient()
    if not llm.is_enabled():
        return {"status": "NOT YET RUN", "reason": "LLM_PROVIDER=none or RAG_OFFLINE=1"}

    n_ans = n_un = corr = abst_ok = halluc = 0
    total_tokens = 0
    total_cost = 0.0
    rows = []
    for g in golden:
        res = no_rag_answer(g["question"], client=llm)
        total_tokens += res["tokens"]
        total_cost += res["cost_usd"]
        if g["answerable"]:
            n_ans += 1
            ok = (not res["abstained"]) and all(str(f).lower() in res["answer"].lower() for f in g.get("facts", []))
            corr += int(ok)
        else:
            n_un += 1
            abst_ok += int(res["abstained"])
            halluc += int(not res["abstained"])
        rows.append({"question": g["question"], **res})

    return {
        "status": "COMPLETED",
        "answer_acc": corr / n_ans if n_ans else 0.0,
        "abstain_acc": abst_ok / n_un if n_un else 0.0,
        "hallucination": halluc / n_un if n_un else 0.0,
        "tokens": total_tokens,
        "cost_usd": round(total_cost, 6),
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser(description="Run LLM-as-judge and compare with human hand scores.")
    ap.add_argument("--golden", default="data/golden.jsonl")
    ap.add_argument("--compare-human", default="data/human_scores_15.csv")
    ap.add_argument("--judge-results", default="results/judge_results.json")
    args = ap.parse_args()

    client = LLMClient()
    if not client.is_enabled():
        print("LLM-as-Judge: NOT YET RUN (LLM_PROVIDER=none / offline mode).")
        print("No-RAG Baseline: NOT YET RUN (set LLM_PROVIDER=gemini|anthropic|ollama and unset RAG_OFFLINE to run).")
        if os.path.isfile(args.compare_human):
            with open(args.compare_human, encoding="utf-8", newline="") as f:
                filled = sum(1 for r in csv.DictReader(f) if (r.get("human_faithfulness_1_to_5") or "").strip())
            print(f"Human scoring sheet: {args.compare_human} ({filled}/15 rows scored by hand).")
        return

    if os.path.isfile(args.judge_results):
        with open(args.judge_results, encoding="utf-8") as f:
            data = json.load(f)
        summary = compare_scores(data.get("rows", []), human_csv=args.compare_human)
        print("Judge agreement summary:", json.dumps(summary, indent=2))
    else:
        print(f"Provider {client.provider!r} enabled; run evaluation with LLM enabled to populate {args.judge_results}.")


if __name__ == "__main__":
    main()
