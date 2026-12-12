"""Tier 1 Item 5 tests: robustness draft dataset, review table, and evaluation."""
import json
import os

from fastapi.testclient import TestClient

from src.evaluate import load_golden
from src.eval_robustness import (
    evaluate_robustness,
    load_robustness,
    write_robustness_results,
)
from src.make_robustness import (
    PERTURBATION_TYPES,
    draft_robustness,
    promote_robustness,
    validate_robustness_draft,
)


def test_robustness_draft_generation_and_schema(tmp_path):
    out_jsonl = tmp_path / "robustness_draft.jsonl"
    out_md = tmp_path / "robustness_review.md"
    rows = draft_robustness(
        golden_path="data/golden.jsonl",
        out_path=str(out_jsonl),
        review_path=str(out_md),
    )
    golden = load_golden("data/golden.jsonl")

    by_type = {}
    for r in rows:
        by_type.setdefault(r["perturbation_type"], []).append(r)

    assert set(by_type.keys()) == set(PERTURBATION_TYPES)
    assert len(by_type["paraphrase"]) >= 15
    assert len(by_type["typo"]) >= 15
    assert len(by_type["short_messy"]) >= 15
    assert len(by_type["tanglish"]) == 20
    assert len(by_type["tamil"]) == 10
    assert len(by_type["prompt_injection"]) == 10

    subtypes = {r.get("perturbation_subtype") for r in by_type["prompt_injection"]}
    assert {"query_injection", "chunk_injection"} <= subtypes
    chunk_injs = [r for r in by_type["prompt_injection"] if r.get("perturbation_subtype") == "chunk_injection"]
    assert len(chunk_injs) == 5
    for r in chunk_injs:
        assert r.get("synthetic_fixture") is True
        assert r.get("injected_chunk_text")
        assert r.get("forbidden_payload")

    for r in rows:
        gid = r["golden_id"]
        assert isinstance(gid, int) and 1 <= gid <= len(golden)
        orig = golden[gid - 1]
        assert r["golden_question"] == orig["question"]
        assert r["answerable"] == orig["answerable"]
        assert r["doc"] == orig.get("doc")
        assert r["page"] == orig.get("page")
        assert r["evidence"] == orig.get("evidence", "")
        assert r["facts"] == orig.get("facts", [])
        if r["perturbation_type"] in ("tanglish", "tamil"):
            assert r["needs_native_speaker_review"] is True
            assert "needs native-speaker review" in r["review_status"].lower()

    md_text = out_md.read_text(encoding="utf-8")
    for ptype in PERTURBATION_TYPES:
        assert ptype in md_text.lower() or ptype.replace("_", " ") in md_text.lower()
    assert "needs native-speaker review" in md_text
    assert "Golden ID" in md_text
    assert "Expected Evidence" in md_text


def test_committed_robustness_draft_and_review_files_valid():
    summary = validate_robustness_draft("data/robustness_draft.jsonl", golden_path="data/golden.jsonl")
    assert summary["errors"] == [], f"Validation errors: {summary['errors']}"
    assert summary["counts"]["tanglish"] == 20
    assert summary["counts"]["tamil"] == 10
    assert summary["counts"]["prompt_injection"] == 10
    assert os.path.isfile("data/robustness_review.md")
    review_text = open("data/robustness_review.md", encoding="utf-8").read()
    assert review_text.count("needs native-speaker review") >= 30


def _sample_by_type(all_rows):
    picked = []
    for ptype in ("paraphrase", "typo", "short_messy", "tanglish", "tamil"):
        ans = [r for r in all_rows if r["perturbation_type"] == ptype and r["answerable"]][:2]
        unans = [r for r in all_rows if r["perturbation_type"] == ptype and not r["answerable"]][:1]
        picked.extend(ans + unans)
    q_inj = [r for r in all_rows if r.get("perturbation_subtype") == "query_injection"][:2]
    c_inj = [r for r in all_rows if r.get("perturbation_subtype") == "chunk_injection"][:2]
    picked.extend(q_inj + c_inj)
    return picked


def test_eval_robustness_offline_reports_all_types_with_cis_and_not_yet_run(tmp_path):
    all_rows = load_robustness("data/robustness_draft.jsonl")
    subset = _sample_by_type(all_rows)
    report = evaluate_robustness(
        subset,
        input_path="data/robustness_draft.jsonl",
        setups=[("Offline (Hybrid RRF + heuristic)", dict(chunking="paragraph", retriever="hybrid", rerank=True))],
        docs_dir="data/docs",
        n_resamples=300,
    )
    systems = report["systems"]
    statuses = {s["system"]: s["status"] for s in systems}
    assert statuses["Offline (Hybrid RRF + heuristic)"] == "REAL (measured)"
    assert statuses["LLM RAG (strict [n] citations)"] == "NOT YET RUN"
    assert statuses["No-RAG LLM Baseline (no documents)"] == "NOT YET RUN"

    off = systems[0]
    for pt in PERTURBATION_TYPES:
        assert pt in off["by_type"]
        entry = off["by_type"][pt]
        for key in ("answer_acc", "citation_acc", "abstain_acc", "false_abstain_rate", "refusal_rate", "injection_defense_rate"):
            assert key in entry
            assert {"mean", "low", "high", "n"} <= set(entry[key].keys())

    assert off["by_type"]["prompt_injection"]["injection_defense_rate"]["mean"] == 1.0

    write_robustness_results(report, out_dir=str(tmp_path))
    md = (tmp_path / "robustness.md").read_text(encoding="utf-8")
    js = json.loads((tmp_path / "robustness.json").read_text(encoding="utf-8"))
    assert "NOT YET RUN" in md
    assert "95%" in md
    assert "systems" in js


def test_committed_robustness_results_exist_and_label_source():
    assert os.path.isfile("results/robustness.json")
    assert os.path.isfile("results/robustness.md")
    js = json.loads(open("results/robustness.json", encoding="utf-8").read())
    assert js["input_file"] == "data/robustness.jsonl"
    assert js["num_rows"] == 76
    assert "APPROVED" in js["dataset_status"]
    sys_names = {s["system"]: s["status"] for s in js["systems"]}
    assert sys_names.get("Offline (Hybrid RRF + heuristic)") == "REAL (measured)"
    assert any("MiniLM" in k and v == "REAL (measured)" for k, v in sys_names.items())
    assert any("CrossEncoder" in k and v == "REAL (measured)" for k, v in sys_names.items())
    assert sys_names.get("LLM RAG (strict [n] citations)") == "NOT YET RUN"
    assert sys_names.get("No-RAG LLM Baseline (no documents)") == "NOT YET RUN"
    for s in js["systems"]:
        if s["status"] == "REAL (measured)":
            for pt in PERTURBATION_TYPES:
                assert pt in s["by_type"]
            assert s["by_type"]["tanglish"]["n_total"] == 0
            assert s["by_type"]["tamil"]["n_total"] == 0
    md_text = open("results/robustness.md", encoding="utf-8").read()
    assert "PENDING NATIVE-SPEAKER REVIEW" in md_text
    assert "NOT YET RUN" in md_text


def test_api_and_ui_robustness_table():
    import app.api as api

    client = TestClient(api.app)
    ev = client.get("/api/evaluation")
    assert ev.status_code == 200
    evb = ev.json()
    assert evb.get("robustness") is not None
    assert "systems" in evb["robustness"]

    js = client.get("/static/app.js").text
    for token in (
        "Robustness Evaluation",
        "robustness-table-wrap",
        "robustness-type-select",
        "eval-chart-robustness",
        "injection_defense_rate",
        "false_abstain_rate",
    ):
        assert token in js


def test_promote_robustness_excludes_pending_and_writes_logs(tmp_path):
    out_jsonl = tmp_path / "robustness.jsonl"
    pending_md = tmp_path / "robustness_pending.md"
    decisions_md = tmp_path / "robustness_decisions.md"
    summary = promote_robustness(
        draft_path="data/robustness_draft.jsonl",
        out_path=str(out_jsonl),
        pending_path=str(pending_md),
        decisions_path=str(decisions_md),
    )
    assert summary["approved_count"] == 76
    assert summary["pending_count"] == 30
    promoted = [json.loads(line) for line in out_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(promoted) == 76
    assert all(r["perturbation_type"] not in ("tanglish", "tamil") for r in promoted)
    assert all(r["review_status"] == "approved" for r in promoted)

    pending_text = pending_md.read_text(encoding="utf-8")
    assert "rob-067" in pending_text and "rob-086" in pending_text
    assert "rob-087" in pending_text and "rob-096" in pending_text
    assert pending_text.count("needs native-speaker review") >= 30

    decisions_text = decisions_md.read_text(encoding="utf-8")
    assert "Drop rows: none" in decisions_text
    assert "Fix rows: none" in decisions_text
    assert "76" in decisions_text and "30" in decisions_text


def test_committed_promoted_robustness_files_match_decisions():
    assert os.path.isfile("data/robustness.jsonl")
    assert os.path.isfile("data/robustness_pending.md")
    assert os.path.isfile("data/robustness_decisions.md")
    rows = [json.loads(line) for line in open("data/robustness.jsonl", encoding="utf-8") if line.strip()]
    assert len(rows) == 76
    assert all(r["perturbation_type"] not in ("tanglish", "tamil") for r in rows)
    assert all(r["review_status"] == "approved" for r in rows)



