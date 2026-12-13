# FindSRM

[![FindSRM CI](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml/badge.svg)](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml)

> **Unofficial student project.** Not affiliated with SRM Institute of Science and Technology (SRMIST). Uses public official documents only, stores zero personal data, and advises verifying critical rules with official SRMIST offices.

**FindSRM** is an offline-first hybrid Retrieval-Augmented Generation (RAG) assistant and statistical benchmark built for querying SRMIST public academic regulations, FSH calendars, and examination ordinances with page-level citations and strict abstention guardrails.

---

## Quickstart (Windows)

```powershell
# 1. Install dependencies (or requirements-ci.txt for lightweight offline mode)
pip install -r requirements.txt

# 2. Run FindSRM locally on port 8001 (port 8000 may be occupied on Windows)
python -m uvicorn app.api:app --reload --port 8001

# 3. Run full test suite and CI regression gate
python -m pytest -q
python scripts/ci_check.py
```

Open **http://127.0.0.1:8001** in your browser. Optional live Gemini mode uses gitignored `.env` (see `.env.example` and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)).

---

## Real Screenshots (Desktop `1280x800` & Mobile `390x844`)

| Chat (Highlighted Citation & Batch Filter) | Evaluation Dashboard (95% CIs & Caveats) | Mobile Chat (`390px`) |
|---|---|---|
| ![Desktop Chat](docs/screenshots/desktop_chat.png) | ![Desktop Evaluation](docs/screenshots/desktop_eval.png) | ![Phone Chat](docs/screenshots/phone_chat.png) |

More screenshots, wireframes, and usability protocol: [`docs/UX.md`](docs/UX.md) · [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/REPORT.md`](docs/REPORT.md).

---

## Metric Definitions

- **Recall@k (`n=71` answerable):** Fraction of answerable questions where every required evidence span appears in the top-3 retrieved chunks.
- **MRR (`n=71` answerable):** Mean Reciprocal Rank (`1 / rank`) of the first matching evidence chunk.
- **Answer Accuracy (`n=71` answerable):** Fraction of answerable questions where the system did not abstain and included all expected ground-truth facts.
- **Citation Accuracy (`n=71` answerable):** Fraction where a cited chunk actually contains the required expected evidence text.
- **Abstain Accuracy / Hallucination (`n=15` unanswerable):** Correct refusal rate on out-of-scope queries (`Abstain Acc = 1 - Hallucination`).
- **Statistical Uncertainty:** All intervals are 95% seeded percentile bootstrap CIs (`n=2,000` resamples); comparisons use paired bootstrap tests (`src/stats.py`).

---

## Measured Headline Results (`data/golden.jsonl`, n = 86)

| System | Status | Recall@k (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q | Tokens | Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No-RAG LLM Baseline (`gemini-3.5-flash-lite`) | REAL (measured) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.93 [0.80, 1.00] | 0.07 [0.00, 0.20] | 5057.1 | 6,989 | $0.0000 |
| Offline Extractive RAG (`+ reranker (final)`) | REAL (measured) | **0.96 [0.90, 1.00]** | **0.90 [0.83, 0.97]** | **0.90 [0.83, 0.96]** | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | **18.8** | 0 | $0.0000 |
| Best Offline Neural (`TF-IDF+SVD + CrossEncoder`) | REAL (measured) | 0.89 [0.80, 0.96] | 0.83 [0.75, 0.92] | 0.83 [0.75, 0.92] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 1128.1 | 0 | $0.0000 |
| LLM RAG (`Hybrid + heuristic`, Gemini) | REAL (measured) | **0.96 [0.90, 1.00]** | 0.85 [0.76, 0.93] | **0.90 [0.83, 0.96]** | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 4322.6 | 87,021 | $0.0000 |
| LLM RAG (`MiniLM + heuristic`, Gemini) | REAL (measured) | 0.85 [0.75, 0.93] | 0.76 [0.66, 0.86] | 0.80 [0.70, 0.89] | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 2903.2 | 82,043 | $0.0000 |
| LLM RAG (`MiniLM + CrossEncoder`, Gemini) | REAL (measured) | 0.79 [0.68, 0.87] | 0.73 [0.63, 0.83] | 0.77 [0.68, 0.86] | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 6346.4 | 79,664 | $0.0000 |
| LLM-as-Judge (1–5 Faithfulness & Relevance) | **NOT YET VALIDATED against human scores** | — | — | Faithfulness `4.67 [4.44, 4.91]` | Relevance `4.66 [4.42, 4.86]` | — | — | 113,801 | $0.0000 |

- **Robustness (`results/robustness.md`, `n=76` approved):** Paraphrases `0.89–0.94`, Short messy `0.79–0.84`, Prompt-injection defense **`1.00 [1.00, 1.00]`**, Typos `0.11`; 30 Tanglish/Tamil queries remain `PENDING NATIVE-SPEAKER REVIEW`, and LLM robustness remains `NOT YET RUN`.
- **Web Audit (`results/lighthouse.json`, Lighthouse `12.8.2`):** Accessibility **`100 / 100`**, Best Practices **`96 / 100`**, SEO **`90 / 100`**, Performance **`87 / 100`** (`CLS = 0`).

---

## Documentation & Key Scripts

- Full MCA Project Report: [`docs/REPORT.md`](docs/REPORT.md) | One-Page Guide Brief: [`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md)
- Architecture & UX: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | [`docs/UX.md`](docs/UX.md)
- Viva Q&A (40 questions): [`docs/VIVA.md`](docs/VIVA.md) | Contributions: [`docs/CONTRIBUTIONS.md`](docs/CONTRIBUTIONS.md)
- User Study Protocol: [`docs/USER_STUDY.md`](docs/USER_STUDY.md) | Deployment & Licensing: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)

---

## What CI Covers & What It Cannot Cover

### What CI Covers
- Automated unit, API, security, and doc tests (`pytest`) under `RAG_OFFLINE=1` & `CI_SKIP_NEURAL=1` (`requirements-ci.txt`).
- Synthetic fixture regression gate (`scripts/ci_check.py`) ensuring offline hybrid retrieval stays above `tests/fixtures/baseline_thresholds.json`, plus committed schema validation (`results/results.json`).

### What CI Cannot Cover
1. **Corpus Gaps & Copyrighted PDFs:** `3/8` manifest documents (`MCA Regulations 2020`, `FSH Calendar 2025-2026`, `Ordinance for Examinations`) are indexed; `Fees`, `Hostel`, `Placements`, `Malpractice`, and `Revaluation` circulars await manual download (`data/docs_manifest.csv`). Downloaded PDFs (`data/raw_docs/*.pdf`) are gitignored and `.dockerignore`d.
2. **Neural & Live LLM API Calls:** CI skips downloading multi-hundred-MB neural models (`CI_SKIP_NEURAL=1`) and holds no live API keys (never commits `.env`); neural and live Gemini runs are benchmarked locally and committed as metrics-only JSON/Markdown artifacts.
3. **Human Validation Pending:** Judge human agreement (`data/hand_scores_template.csv` — `NOT YET VALIDATED against human scores`), classmate SUS study (`NOT YET RUN`), and Docker build/run (Docker Desktop daemon stopped) remain explicitly unrun until completed by hand.
