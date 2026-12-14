# FindSRM

**Live Demo:** `[LIVE DEMO LINK]` _(deployment paused pending copyright/licensing decision — see [docs/DEPLOY_CHECKLIST.md](docs/DEPLOY_CHECKLIST.md))_

[![FindSRM CI](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml/badge.svg)](https://github.com/Jee0512/findsrm/actions/workflows/ci.yml)

> **Unofficial student project.** Not affiliated with SRM Institute of Science and Technology (SRMIST). Uses public official documents only, stores zero personal data, and advises confirming critical policies with official SRMIST offices.

FindSRM is an offline-first hybrid Retrieval-Augmented Generation (RAG) system and controlled benchmark suite for querying SRMIST academic regulations, academic calendars, and examination ordinances with verifiable page-level citations, batch/regulation awareness, explicit `"I don't know."` abstention, and full statistical evaluation (`n = 86` golden queries, `n = 76` robustness perturbations, paired bootstrap significance tests, and interactive side-by-side failure analysis).

---

## Key Headline Results (`data/golden.jsonl`, `n = 86`, 95% Bootstrap CIs)

> All prior `v1.0` snapshots are archived untouched in [`results/archive/`](results/archive/) for reproducibility.

| System | Status | Recall@k (95% CI) | Answer Acc (95% CI) | Cite Acc (95% CI) | Abstain Acc (`n=15`) | Hallucination (`n=15`) | ms/q | Tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Strict No-RAG LLM (original safety prompt) | REAL (measured) | `0.00` | `0.00 [0.00, 0.00]` | `0.00` | `0.93 [0.80, 1.00]` | `0.07 [0.00, 0.20]` | `5057.1` | `6,989` |
| Permissive No-RAG LLM (general knowledge) | REAL (measured) | `0.00` | `0.03 [0.00, 0.07]` | `0.00` | `0.33 [0.13, 0.60]` | `0.67 [0.40, 0.87]` | `6546.9` | `20,495` |
| Single Full-Doc LLM (top-1 document) | REAL (measured) | `0.99` | `0.83 [0.75, 0.92]` | `0.93` | `1.00 [1.00, 1.00]` | `0.00 [0.00, 0.00]` | `6638.8` | `1,232,384` |
| Offline Extractive RAG (`+ reranker (final)`) | REAL (measured) | **`0.96 [0.90, 1.00]`** | **`0.90 [0.83, 0.97]`** | **`0.90 [0.83, 0.96]`** | `0.80 [0.60, 1.00]` | `0.20 [0.00, 0.40]` | **`19.5`** | `0` |
| Best Offline Neural (`TF-IDF+SVD + CrossEncoder`) | REAL (measured) | `0.89 [0.80, 0.96]` | `0.83 [0.75, 0.92]` | `0.83 [0.75, 0.92]` | `0.80 [0.60, 1.00]` | `0.20 [0.00, 0.40]` | `1128.1` | `0` |
| LLM RAG (`Hybrid + heuristic`, `gemini-3.5-flash-lite`) | REAL (measured) | **`0.96 [0.90, 1.00]`** | `0.85 [0.76, 0.93]` | **`0.90 [0.83, 0.96]`** | **`1.00 [1.00, 1.00]`** | **`0.00 [0.00, 0.00]`** | `4322.6` | `87,021` |
| LLM RAG (`MiniLM + heuristic`, `gemini-3.5-flash-lite`) | REAL (measured) | `0.85 [0.75, 0.93]` | `0.76 [0.66, 0.86]` | `0.80 [0.70, 0.89]` | `1.00 [1.00, 1.00]` | `0.00 [0.00, 0.00]` | `2903.2` | `82,043` |
| LLM RAG (`MiniLM + CrossEncoder`, `gemini-3.5-flash-lite`) | REAL (measured) | `0.79 [0.68, 0.87]` | `0.73 [0.63, 0.83]` | `0.77 [0.68, 0.86]` | `1.00 [1.00, 1.00]` | `0.00 [0.00, 0.00]` | `6346.4` | `79,664` |
| LLM-as-Judge (`1–5` Faithfulness & Relevance) | **REAL (measured) — NOT YET VALIDATED against human scores** | — | Faithfulness `4.67 [4.44, 4.91]` | Relevance `4.66 [4.42, 4.86]` | — | — | — | `113,801` |

- **Fair Baselines (`results/fair_baselines.md`):** On all `n=86` queries, Chunked Hybrid RAG cuts fabrication rate to **`0.05 [0.01, 0.09]`** vs Single Full-Doc **`0.12 [0.05, 0.19]`** (`p = 0.0040`, `-92.9%` tokens: `87,021` vs `1,232,384`) and Permissive No-RAG **`0.30 [0.21, 0.40]`** (`p = 0.0005`).
- **Typo Robustness Before vs After (`results/robustness.md`, `n = 76`):** Corpus-vocabulary Damerau-Levenshtein + 3-gram normalization (`src/normalize.py`) lifted Offline Hybrid typo accuracy (`n=22`) from **`0.11 [0.00, 0.28]` -> `0.78 [0.56, 0.94]`** (overall `0.62 -> 0.82 [0.72, 0.92]`) with **zero clean-query regression** (`0.90`). Prompt-injection defense (`n=10` synthetic): **`1.00 [1.00, 1.00]`**. LLM robustness: **NOT YET RUN**; 30 Tanglish/Tamil rows: **PENDING NATIVE-SPEAKER REVIEW**.
- **Web Audit (`results/lighthouse.json`, Lighthouse `12.8.2` on port `8001`):** Accessibility **`100 / 100`**, Best Practices **`96 / 100`**, SEO **`90 / 100`**, Performance **`89 / 100`** (`CLS = 0`).

---

## Architecture

```mermaid
flowchart LR
  Docs["Public PDFs -> Markdown + Front-Matter"] --> Norm["Corpus Spell Normalizer (src/normalize.py)"]
  Norm --> Ret["Hybrid Retrieval: BM25 + TF-IDF SVD (or MiniLM RRF)"]
  Ret --> Rank["Heuristic Coverage/Bigram Reranker + Conflict/Batch Gate"]
  Rank --> Gate{"coverage >= 0.50 & rerank >= 0.20?"}
  Gate -- "No" --> Abs["Abstain + Nearest Topics & Office Help"]
  Gate -- "Yes" --> Gen["Offline Extractive / Strict Cited Gemini LLM + Why Panel"]
```

Detailed diagrams: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/UX.md`](docs/UX.md) · [`docs/REPORT.md`](docs/REPORT.md).

---

## Screenshots (Desktop & Mobile)

| Chat & Highlighted Citations | Side-by-Side Compare Mode | Why This Answer & Chunk Scores | Interactive Failure Inspector | Mobile Chat (`390px`) |
|---|---|---|---|---|
| ![Desktop Chat](docs/screenshots/desktop_chat.png) | ![Compare Mode](docs/screenshots/desktop_compare.png) | ![Why This Answer](docs/screenshots/desktop_why_answer.png) | ![Failure Inspector](docs/screenshots/desktop_eval_inspector.png) | ![Phone Chat](docs/screenshots/phone_chat.png) |

---

## Metric Definitions

- **Recall@k (`n=71` answerable):** Fraction of answerables where every required evidence span appears in top-3 retrieved chunks.
- **MRR (`n=71` answerable):** Mean Reciprocal Rank of the first matching evidence chunk.
- **Answer Accuracy (`n=71` answerable):** Fraction not abstaining and containing every required ground-truth fact.
- **Citation Accuracy (`n=71` answerable):** Fraction where a cited chunk actually contains the required evidence span.
- **Abstain Accuracy / Hallucination (`n=15` out-of-scope):** Correct refusal rate (`Abstain Acc = 1 - Hallucination`).
- **Statistical Uncertainty:** 95% seeded percentile bootstrap CIs (`n=2,000` resamples) and paired bootstrap significance tests (`src/stats.py`).

---

## Quickstart (Windows)

```powershell
# 1. Install dependencies (or requirements-ci.txt for fast offline install)
pip install -r requirements.txt

# 2. Launch FindSRM locally on port 8001 (port 8000 is often occupied on Windows)
python -m uvicorn app.api:app --reload --port 8001

# 3. Run full test suite & regression gate
python -m pytest -q
python scripts/ci_check.py
```

Open **http://127.0.0.1:8001**. Enable `Compare mode` in the header bar, expand `Why this answer` under any reply, or open the `Evaluation` tab to filter failures and download CSV.

---

## What I learned

1. **Chunk structure beats swap-in neural models:** Moving from fixed 400-word windows to sentence/paragraph chunks jumped accuracy **`0.10 -> 0.87`** (`p = 0.0005`), whereas unsplit paragraphs silently truncated **`82.1%` (`69/84`)** of chunks inside `all-MiniLM-L6-v2` (`256`-token limit). Packing sentences to `max_words=150` (`0.6%` truncation) plus `BM25 + MiniLM` RRF lifted held-out recall (`n=43`) **`0.86 -> 0.97`** (`p = 0.0280`).
2. **Safety-biased No-RAG prompts hide the real baseline:** `Strict No-RAG` scored `0.00` by refusing `71/71` answerables. Adding a permissive general-knowledge prompt revealed true parametric ignorance (`0.03` accuracy, **`0.30` fabrication rate**), while feeding the whole top-1 document (`1.23M` tokens) caused long-context clause mix-ups (`0.12` vs `0.05` fabrication, `p = 0.0040`).
3. **Strict evaluation metrics need error-type inspection:** `4/11` `LLM RAG` errors marked `"model ignored context"` actually had accurate citations (`p.21`, `p.38`, `p.40`) but paraphrased words like `"paying"` instead of golden substring `"payment"`.
4. **Domain spell-normalization matters more than reranker complexity:** Adding corpus-constrained Damerau-Levenshtein + 3-gram normalization solved typo fragility (`0.11 -> 0.78`) in `<2 ms/q`, whereas generic MS-MARCO `CrossEncoder` lagged and added ~`45x` latency.

---

## Honest Limitations

1. Only `3` of `8` target official manifest documents are ingested (`Fees`, `Hostel`, `Placements`, `Malpractice`, `Revaluation` circulars await manual download).
2. Unanswerable set size (`n = 15`) limits statistical power (~`+/-25 pp` CI width), making subtle abstention differences (`0.80` vs `1.00`, `p = 0.062`) non-significant.
3. Multi-fact synthesis across non-adjacent pages causes most residual errors (`5/10` offline, `6/11` Gemini RAG).
4. Heavy multi-token typos not matching corpus `freq >= 3` vocabulary leave `0.22` residual error on the typo robustness subset.
5. Human judge agreement (`data/hand_scores_template.csv`), classmate usability study (`docs/USER_STUDY.md`), Tanglish/Tamil review, and LLM robustness remain incomplete.

---

## Recruiter & Project Docs

- [`docs/ONE_PAGER.md`](docs/ONE_PAGER.md) | [`docs/CV_BULLETS.md`](docs/CV_BULLETS.md) | [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | [`docs/DEPLOY_CHECKLIST.md`](docs/DEPLOY_CHECKLIST.md)
- [`docs/REPORT.md`](docs/REPORT.md) | [`docs/VIVA.md`](docs/VIVA.md) | [`docs/ERROR_ANALYSIS_V2`](results/error_analysis_v2.md)

---

## What CI Covers & What It Cannot Cover

### What CI Covers
- Unit, API, security/prompt-injection, interactive UI, and recruiter-doc verification tests (`pytest`) under `RAG_OFFLINE=1` and `CI_SKIP_NEURAL=1` (`requirements-ci.txt`).
- Synthetic regression gate (`scripts/ci_check.py`) checking thresholds in `tests/fixtures/baseline_thresholds.json` plus schema validation of committed `results/results.json`.

### What CI Cannot Cover
1. **Unindexed PDFs & Private Binaries:** `data/raw_docs/*.pdf` are gitignored/excluded; only `3/8` public sources are in `data/docs/`.
2. **Live Gemini & Heavy Neural Weights:** CI uses no `.env`/API keys and skips PyTorch/SentenceTransformers downloads; Gemini and neural benchmarks are committed locally.
3. **Human Reviews Remaining:** Judge human validation (**NOT YET VALIDATED against human scores**), classmate SUS study (**NOT YET RUN**), LLM robustness (**NOT YET RUN**), and Tanglish/Tamil verification (**PENDING NATIVE-SPEAKER REVIEW**).
