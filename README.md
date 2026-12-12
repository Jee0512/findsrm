# FindSRM

[![FindSRM CI](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml/badge.svg)](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml)

> **Unofficial student project.** Not affiliated with SRM Institute of Science and Technology (SRMIST). Uses only public documents and always advises verifying critical rules with official SRMIST offices.

FindSRM is a retrieval-augmented question answering (RAG) assistant and evaluation benchmark built for SRMIST public academic information (regulations, academic calendars, examination ordinances).

## Research Question

> *"How much do chunking strategy, hybrid retrieval, reranking and abstention each improve answer accuracy and reduce hallucination in a university-policy assistant, compared with an LLM answering without retrieval?"*

## Quickstart

```bash
# 1. Install dependencies (use requirements-ci.txt for lightweight offline mode)
pip install -r requirements.txt

# 2. Start the FastAPI server + single-page UI at http://127.0.0.1:8000
uvicorn app.api:app --reload

# 3. Run the local evaluation harness (requires local ingested data/docs)
python -m src.evaluate

# 4. Run the CI verification script locally (synthetic fixture regression gate + results check)
python scripts/ci_check.py
```

## Real Local Evaluation Results (`data/golden.jsonl`)

Results below are from running `python -m src.evaluate` locally against `data/golden.jsonl` (86 questions: 71 answerable including 10 multi-fact, 15 unanswerable; `include_samples=False`, `_Last updated: 2026-12-12 07:55:13 UTC_`):

| Experiment | Recall@k (95% CI) | MRR (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q | Cost |
|---|---|---|---|---|---|---|---|---|
| `baseline: fixed + bm25` | 0.68 [0.56, 0.79] | 0.64 [0.54, 0.75] | 0.10 [0.04, 0.17] | 0.08 [0.03, 0.15] | 0.87 [0.67, 1.00] | 0.13 [0.00, 0.33] | 11.3 | $0.0000 |
| `+ paragraph chunking` | 0.93 [0.86, 0.99] | 0.88 [0.82, 0.94] | 0.87 [0.80, 0.94] | 0.87 [0.79, 0.94] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 29.2 | $0.0000 |
| `+ dense only` | 0.96 [0.90, 1.00] | 0.89 [0.83, 0.94] | 0.86 [0.77, 0.94] | 0.86 [0.77, 0.93] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 30.6 | $0.0000 |
| `+ hybrid (RRF)` | 0.96 [0.90, 1.00] | 0.90 [0.85, 0.96] | 0.87 [0.80, 0.94] | 0.89 [0.82, 0.96] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 28.4 | $0.0000 |
| `+ reranker (final)` | 0.96 [0.90, 1.00] | 0.92 [0.88, 0.97] | 0.90 [0.83, 0.97] | 0.90 [0.83, 0.96] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 35.6 | $0.0000 |

- **LLM Generation / No-RAG Baseline / LLM-as-Judge**: **NOT YET RUN** (no live LLM API key configured yet; offline mode runs with zero API cost).

## What CI Covers & What It Cannot Cover

GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request to `main` with `RAG_OFFLINE=1` and `CI_SKIP_NEURAL=1`, installing only `requirements-ci.txt` (zero secrets, zero API keys, and zero external downloads).

### What CI Covers
1. **Unit, API, UI, and Statistical Tests (`pytest -v -rs`)**: Verifies chunking, ingestion rules, retrieval, citation highlighting, conflict/freshness detection, bootstrap confidence intervals, FastAPI endpoints, and static UI shell checks.
2. **Synthetic Fixture Regression Gate (`scripts/ci_check.py`)**: Runs offline hybrid + reranked RAG evaluation on a strictly **synthetic** fixture corpus (`tests/fixtures/synthetic_docs/`) and synthetic golden set (`tests/fixtures/synthetic_golden.jsonl`), failing the build if any core metric drops below the baseline thresholds in `tests/fixtures/baseline_thresholds.json`.
3. **Committed Results Validation**: Verifies that `results/results.json` and `results/results.md` exist, are non-empty, and pass structural schema validation (numerical metrics and metadata only; no raw PDF text).

### What CI Cannot Cover (and Why)
1. **Real SRMIST PDF Evaluation (`python -m src.evaluate`)**: Downloaded SRMIST documents in `data/raw_docs/` are gitignored because they are copyrighted institutional PDFs and not ours to redistribute. Full golden-set evaluation (`results/results.json`, `results/results.md`) is therefore executed locally and committed as metrics-only artifacts.
2. **Neural Embeddings & Cross-Encoder Reranking**: `tests/test_stage5_models.py::test_minilm_disk_cache_and_cross_encoder` (`all-MiniLM-L6-v2` and `cross-encoder/ms-marco-MiniLM-L-6-v2`) is skipped in CI via `CI_SKIP_NEURAL=1` to avoid multi-hundred-MB `torch` and HuggingFace model downloads on every workflow run. Run `pytest` locally without `CI_SKIP_NEURAL=1` to test neural models.
3. **Live LLM & Judge Runs**: Provider calls require an external API key and budget approval, so CI strictly tests deterministic offline behavior and fake-provider unit tests.
