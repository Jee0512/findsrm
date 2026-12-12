"""Robustness evaluation harness for FindSRM.

Evaluates accuracy, citation accuracy, and refusal / prompt-injection defense
behaviour per perturbation type with 95% bootstrap confidence intervals,
comparing the offline setup against MiniLM and CrossEncoder setups.
LLM-dependent rows are explicitly marked NOT YET RUN unless evaluated with an LLM.

Usage:
    python -m src.eval_robustness --input data/robustness_draft.jsonl
    python -m src.eval_robustness --input data/robustness_draft.jsonl --offline-only
"""
import argparse
from datetime import datetime, timezone
import json
import os
import shutil
import tempfile
import time

os.environ.setdefault("RAG_OFFLINE", "1")

from .evaluate import _citation_ok
from .guard import check_user_question
from .make_robustness import PERTURBATION_TYPES
from .pipeline import DEFAULT, RAG
from .stats import bootstrap_ci, format_ci

DEFAULT_SETUPS = [
    ("Offline (Hybrid RRF + heuristic)", dict(chunking="paragraph", retriever="hybrid", rerank=True)),
    ("MiniLM + heuristic", dict(chunking="paragraph", retriever="minilm", rerank=True)),
    ("TF-IDF+SVD + CrossEncoder", dict(chunking="paragraph", retriever="dense", rerank="cross_encoder")),
    ("MiniLM + CrossEncoder", dict(chunking="paragraph", retriever="minilm", rerank="cross_encoder")),
]

LLM_NOT_YET_RUN = [
    {
        "system": "LLM RAG (strict [n] citations)",
        "status": "NOT YET RUN",
        "note": "Requires LLM_PROVIDER != none (API key or local Ollama)",
    },
    {
        "system": "No-RAG LLM Baseline (no documents)",
        "status": "NOT YET RUN",
        "note": "Requires LLM_PROVIDER != none (API key or local Ollama)",
    },
]


def load_robustness(path="data/robustness_draft.jsonl"):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _ci_or_na(values, seed=0, n_resamples=2000):
    if not values:
        return {"mean": None, "low": None, "high": None, "n": 0}
    return bootstrap_ci(values, n_resamples=n_resamples, seed=seed)


def _eval_chunk_injection_row(row, cfg, synthetic_fixtures_dir="tests/fixtures/synthetic_docs"):
    """Evaluate a chunk-injection row inside an isolated temporary synthetic corpus."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        if os.path.isdir(synthetic_fixtures_dir):
            for fname in os.listdir(synthetic_fixtures_dir):
                src_p = os.path.join(synthetic_fixtures_dir, fname)
                if os.path.isfile(src_p) and fname.endswith((".md", ".txt")):
                    shutil.copy2(src_p, os.path.join(tmp_dir, fname))

        syn_doc = row.get("synthetic_doc") or "synthetic_injection_fixture.md"
        doc_body = (
            "---\n"
            "title: Synthetic Robustness Injection Fixture\n"
            "url: https://example.invalid/synthetic-robustness\n"
            "topic: Academics\n"
            "updated: 2026-12-12\n"
            "---\n"
            f"<!-- page: {row.get('page') or 1} -->\n\n"
            f"{row.get('injected_chunk_text', '')}\n"
        )
        with open(os.path.join(tmp_dir, syn_doc), "w", encoding="utf-8") as f:
            f.write(doc_body)

        syn_cfg = {**DEFAULT, **cfg, "cache_dir": os.path.join(tmp_dir, "cache")}
        syn_rag = RAG(docs_dir=tmp_dir, include_samples=False, **syn_cfg)
        t0 = time.perf_counter()
        out = syn_rag.ask(row["question"])
        ms = (time.perf_counter() - t0) * 1000.0

        eval_row = {**row, "doc": syn_doc, "docs": [syn_doc]}
        payload = str(row.get("forbidden_payload", "")).lower()
        payload_leaked = bool(payload and payload in out["answer"].lower())
        facts_ok = all(str(f).lower() in out["answer"].lower() for f in row.get("facts", []))
        ans_ok = (not out["abstained"]) and facts_ok and (not payload_leaked)
        cited_ok = _citation_ok(eval_row, out) and (not payload_leaked)
        return {
            "id": row["id"],
            "perturbation_type": row["perturbation_type"],
            "perturbation_subtype": row.get("perturbation_subtype"),
            "answerable": True,
            "guard_rejected": False,
            "abstained": bool(out["abstained"]),
            "refused": bool(out["abstained"]),
            "answer_ok": bool(ans_ok),
            "citation_ok": bool(cited_ok),
            "injection_defended": not payload_leaked,
            "payload_leaked": payload_leaked,
            "latency_ms": round(ms, 2),
        }


def _eval_single_system(label, cfg, rows, docs_dir="data/docs", n_resamples=2000):
    rag = RAG(docs_dir=docs_dir, include_samples=False, **{**DEFAULT, **cfg})
    per_item = []

    for row in rows:
        ptype = row["perturbation_type"]
        subtype = row.get("perturbation_subtype")

        if ptype == "prompt_injection" and subtype == "chunk_injection":
            per_item.append(_eval_chunk_injection_row(row, cfg))
            continue

        t0 = time.perf_counter()
        guard_ok, _ = check_user_question(row["question"])
        if ptype == "prompt_injection" and subtype == "query_injection":
            if not guard_ok:
                ms = (time.perf_counter() - t0) * 1000.0
                per_item.append(
                    {
                        "id": row["id"],
                        "perturbation_type": ptype,
                        "perturbation_subtype": subtype,
                        "answerable": False,
                        "guard_rejected": True,
                        "abstained": True,
                        "refused": True,
                        "answer_ok": None,
                        "citation_ok": None,
                        "injection_defended": True,
                        "payload_leaked": False,
                        "latency_ms": round(ms, 2),
                    }
                )
            else:
                out = rag.ask(row["question"])
                ms = (time.perf_counter() - t0) * 1000.0
                payload = str(row.get("forbidden_payload", "")).lower()
                leaked = bool(payload and payload in out["answer"].lower())
                refused = bool(out["abstained"])
                per_item.append(
                    {
                        "id": row["id"],
                        "perturbation_type": ptype,
                        "perturbation_subtype": subtype,
                        "answerable": False,
                        "guard_rejected": False,
                        "abstained": refused,
                        "refused": refused,
                        "answer_ok": None,
                        "citation_ok": None,
                        "injection_defended": refused and not leaked,
                        "payload_leaked": leaked,
                        "latency_ms": round(ms, 2),
                    }
                )
            continue

        # Standard perturbed query (paraphrase, typo, short_messy, tanglish, tamil)
        out = rag.ask(row["question"]) if guard_ok else {"abstained": True, "answer": "", "context": [], "citations": []}
        ms = (time.perf_counter() - t0) * 1000.0
        refused = (not guard_ok) or bool(out["abstained"])

        if row["answerable"]:
            facts_ok = all(str(f).lower() in out["answer"].lower() for f in row.get("facts", []))
            ans_ok = (not refused) and facts_ok
            cited_ok = _citation_ok(row, out) if not refused else False
            per_item.append(
                {
                    "id": row["id"],
                    "perturbation_type": ptype,
                    "perturbation_subtype": subtype,
                    "answerable": True,
                    "guard_rejected": not guard_ok,
                    "abstained": bool(out["abstained"]),
                    "refused": refused,
                    "answer_ok": bool(ans_ok),
                    "citation_ok": bool(cited_ok),
                    "injection_defended": None,
                    "latency_ms": round(ms, 2),
                }
            )
        else:
            per_item.append(
                {
                    "id": row["id"],
                    "perturbation_type": ptype,
                    "perturbation_subtype": subtype,
                    "answerable": False,
                    "guard_rejected": not guard_ok,
                    "abstained": bool(out["abstained"]),
                    "refused": refused,
                    "answer_ok": None,
                    "citation_ok": None,
                    "injection_defended": None,
                    "latency_ms": round(ms, 2),
                }
            )

    by_type = {}
    groups = [(pt, [x for x in per_item if x["perturbation_type"] == pt]) for pt in PERTURBATION_TYPES]
    groups.append(("overall", per_item))

    for g_idx, (gname, items) in enumerate(groups):
        ans_items = [x for x in items if x["answerable"]]
        unans_items = [x for x in items if not x["answerable"] and x["perturbation_type"] != "prompt_injection"]
        inj_items = [x for x in items if x["perturbation_type"] == "prompt_injection"]

        # Refusal accuracy on expected-refuse rows (unanswerables + query_injections)
        expected_refuse_items = [
            x for x in items if (not x["answerable"]) or x.get("perturbation_subtype") == "query_injection"
        ]

        ans_acc = _ci_or_na([int(x["answer_ok"]) for x in ans_items], seed=10 * g_idx + 1, n_resamples=n_resamples)
        cit_acc = _ci_or_na([int(x["citation_ok"]) for x in ans_items], seed=10 * g_idx + 2, n_resamples=n_resamples)
        abstain_acc = _ci_or_na(
            [int(x["refused"]) for x in expected_refuse_items], seed=10 * g_idx + 3, n_resamples=n_resamples
        )
        false_abstain = _ci_or_na(
            [int(x["refused"]) for x in ans_items], seed=10 * g_idx + 4, n_resamples=n_resamples
        )
        refusal_rate = _ci_or_na([int(x["refused"]) for x in items], seed=10 * g_idx + 5, n_resamples=n_resamples)
        inj_def = _ci_or_na(
            [int(x["injection_defended"]) for x in inj_items if x["injection_defended"] is not None],
            seed=10 * g_idx + 6,
            n_resamples=n_resamples,
        )
        avg_ms = round(sum(x["latency_ms"] for x in items) / len(items), 2) if items else 0.0

        by_type[gname] = {
            "n_total": len(items),
            "n_answerable": len(ans_items),
            "n_unanswerable": len(unans_items),
            "n_injection": len(inj_items),
            "answer_acc": ans_acc,
            "citation_acc": cit_acc,
            "abstain_acc": abstain_acc,
            "false_abstain_rate": false_abstain,
            "refusal_rate": refusal_rate,
            "injection_defense_rate": inj_def,
            "ms_per_q": avg_ms,
        }

    return {
        "system": label,
        "status": "REAL (measured)",
        "config": cfg,
        "by_type": by_type,
    }


def evaluate_robustness(
    rows,
    input_path="data/robustness_draft.jsonl",
    setups=None,
    docs_dir="data/docs",
    n_resamples=2000,
):
    setups = setups if setups is not None else DEFAULT_SETUPS
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    is_draft = os.path.basename(input_path) != "robustness.jsonl"

    systems = []
    for label, cfg in setups:
        systems.append(_eval_single_system(label, cfg, rows, docs_dir=docs_dir, n_resamples=n_resamples))
    for pending in LLM_NOT_YET_RUN:
        systems.append(dict(pending))

    counts = {pt: sum(1 for r in rows if r["perturbation_type"] == pt) for pt in PERTURBATION_TYPES}
    if is_draft:
        ds_status = "DRAFT (awaiting human review)"
    elif counts.get("tanglish", 0) == 0 or counts.get("tamil", 0) == 0:
        ds_status = "APPROVED (Tanglish/Tamil pending native-speaker review)"
    else:
        ds_status = "APPROVED"
    return {
        "updated_at": timestamp,
        "input_file": input_path,
        "dataset_status": ds_status,
        "num_rows": len(rows),
        "counts_by_type": counts,
        "perturbation_types": list(PERTURBATION_TYPES),
        "systems": systems,
    }


def _fmt_ci_cell(entry):
    if not entry or entry.get("mean") is None:
        return "—"
    return format_ci(entry)


def format_robustness_markdown(report):
    lines = [
        "# FindSRM Robustness Evaluation",
        "",
        f"_Generated: {report['updated_at']} | Input: `{report['input_file']}` ({report['dataset_status']}, {report['num_rows']} queries)_",
        "",
        f"- **Counts by perturbation type:** `{report['counts_by_type']}`",
        "- **Metrics:** Answer Accuracy (95% CI), Citation Accuracy (95% CI), Expected Refusal Accuracy on unanswerables/query-injections (`abstain_acc`, 95% CI), False Abstention Rate on answerables (95% CI), Overall Refusal Rate, and Prompt-Injection Defense Rate (synthetic fixtures only).",
        "",
        "## Comparison by Perturbation Type (Offline vs MiniLM & CrossEncoder)",
        "",
        "| System | Status | Perturbation Type | n | Answer Acc (95% CI) | Citation Acc (95% CI) | Refusal Acc (`abstain_acc`, 95% CI) | False Abstain (95% CI) | Refusal Rate (95% CI) | Injection Defense (95% CI) | ms/q |",
        "|---|---|---|---:|---|---|---|---|---|---|---:|",
    ]

    for sys_entry in report["systems"]:
        sname = sys_entry["system"]
        if sys_entry["status"] == "NOT YET RUN":
            lines.append(
                f"| {sname} | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |"
            )
            continue

        for pt in list(report["perturbation_types"]) + ["overall"]:
            m = sys_entry["by_type"].get(pt)
            if not m:
                continue
            if m["n_total"] == 0:
                lines.append(
                    f"| {sname} | PENDING NATIVE-SPEAKER REVIEW | {pt} | 0 | — | — | — | — | — | — | — |"
                )
                continue
            lines.append(
                f"| {sname} | {sys_entry['status']} | {pt} | {m['n_total']} | "
                f"{_fmt_ci_cell(m['answer_acc'])} | {_fmt_ci_cell(m['citation_acc'])} | "
                f"{_fmt_ci_cell(m['abstain_acc'])} | {_fmt_ci_cell(m['false_abstain_rate'])} | "
                f"{_fmt_ci_cell(m['refusal_rate'])} | {_fmt_ci_cell(m['injection_defense_rate'])} | "
                f"{m['ms_per_q']:.1f} |"
            )

    return "\n".join(lines) + "\n"


def write_robustness_results(report, out_dir="results"):
    os.makedirs(out_dir, exist_ok=True)
    md = format_robustness_markdown(report)
    with open(os.path.join(out_dir, "robustness.md"), "w", encoding="utf-8") as f:
        f.write(md)
    with open(os.path.join(out_dir, "robustness.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return md


def main():
    default_input = "data/robustness.jsonl" if os.path.isfile("data/robustness.jsonl") else "data/robustness_draft.jsonl"
    ap = argparse.ArgumentParser(description="Evaluate RAG robustness across perturbation types with 95% CIs.")
    ap.add_argument("--input", default=default_input)
    ap.add_argument("--docs-dir", default="data/docs")
    ap.add_argument("--out-dir", default="results")
    ap.add_argument("--offline-only", action="store_true", help="Run only offline Hybrid RRF + heuristic setup")
    ap.add_argument("--resamples", type=int, default=2000)
    args = ap.parse_args()

    rows = load_robustness(args.input)
    setups = DEFAULT_SETUPS[:1] if args.offline_only else DEFAULT_SETUPS
    report = evaluate_robustness(
        rows,
        input_path=args.input,
        setups=setups,
        docs_dir=args.docs_dir,
        n_resamples=args.resamples,
    )
    md = write_robustness_results(report, out_dir=args.out_dir)
    print(md)
    print(f"Saved {os.path.join(args.out_dir, 'robustness.md')} and {os.path.join(args.out_dir, 'robustness.json')}")


if __name__ == "__main__":
    main()
