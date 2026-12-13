# FindSRM: An Offline-First Hybrid RAG Assistant and Statistical Benchmark for Institutional Academic Documents

**Degree Track:** Master of Computer Applications (MCA) Project Report (`2025–2026`)  
**Repository:** https://github.com/Jee0512/findsrm  
**Disclaimer:** Unofficial student-built research prototype. Not affiliated with SRM Institute of Science and Technology (SRMIST).

---

## Abstract

Students frequently rely on dense university PDFs—academic regulations, semester calendars, and examination ordinances—where misreading a percentage, deadline, or regulation year leads to severe academic consequences. General-purpose Large Language Models (LLMs) without retrieval either hallucinate unverified rules or refuse nearly every domain-specific query (`0.00 [0.00, 0.00]` answer accuracy on our 71 answerable SRMIST benchmark questions). **FindSRM** addresses this through an offline-first, modular Retrieval-Augmented Generation (RAG) system combining metadata-tagged paragraph chunking, hybrid BM25 + TF-IDF SVD retrieval fused via Reciprocal Rank Fusion (RRF), deterministic/neural reranking, dual-threshold abstention gating, prompt-injection sanitization, and verifiable inline page citations. Across an 86-question golden benchmark (`71` answerable including `10` multi-fact, `15` unanswerable), switching from fixed 60-word BM25 retrieval (`0.10` answer accuracy) to paragraph chunking (`0.87`) yielded a statistically significant **`+0.775`** gain (`p = 0.0005`). Grounding `gemini-3.5-flash-lite` (`370` live API calls, `$0.00` free-tier cost) with Hybrid RAG increased answer accuracy by **`+0.845` (`p = 0.0005`)** to **`0.85 [0.76, 0.93]`** with **`0.00 [0.00, 0.00]`** unanswerable hallucinations, while the offline extractive pipeline achieved **`0.90 [0.83, 0.97]`** answer accuracy at **`18.8 ms/q`**. Hybrid lexical-dense retrieval also significantly outperformed `all-MiniLM-L6-v2` neural variants (`0.85` vs `0.76` and `0.73`, `p <= 0.012`), and a Lighthouse web audit recorded **`100 / 100`** Accessibility. Human judge validation (`15`-row sample) and classmate usability (`SUS`) testing remain reserved for genuine human scoring `[TO FILL: Final SUS & Human Judge Summary]`.

---

## 1. Introduction

University students navigate dozens of public documents scattered across faculty portals: multi-year curriculum regulations, faculty-specific academic calendars, examination ordinances, malpractice schedules, scholarship rules, and hostel handbooks. Searching raw PDFs manually is slow on mobile devices, while querying ungrounded LLMs risks confident hallucinations on institution-specific numbers (such as minimum attendance thresholds, condonation limits, revaluation fees/windows, or third-examiner triggers). FindSRM explores whether a lightweight, transparent, offline-capable RAG pipeline—paired with strict abstention gates, regulation-year awareness, and statistical evaluation—can deliver verifiable policy answers while quantifying exact engineering trade-offs.

---

## 2. Problem Statement

General chatbots lack access to private or institutional updates, cannot cite verifiable page numbers inside university ordinances, and frequently blur distinct admission cohorts (such as `2020` vs `2024` or `2025` regulations). Conversely, naively slicing PDFs into fixed-length word chunks breaks statutory clauses across chunk boundaries and fails on exact clause codes (`R.8.3`, `CLA-4`). There is a need for an open, auditable academic QA assistant with rigorous statistical testing across retrieval paradigms, robustness stress tests, and explicit guardrails against unanswerable and adversarial prompts.

---

## 3. Objectives

1. Ingest public SRMIST documents cleanly into page-tagged Markdown with `regulation_year` and `programme` metadata, keeping copyrighted PDFs excluded from version control.
2. Quantify the individual causal impact of chunking strategy, sparse/dense/neural retrieval, rank fusion, reranking, and abstention thresholding using 95% bootstrap confidence intervals (`n=2,000`) and paired bootstrap hypothesis tests.
3. Compare No-RAG LLM generation, offline extractive RAG, and strict-citation live LLM RAG (`gemini-3.5-flash-lite`) under identical retrieval/evaluation protocols.
4. Measure robustness under paraphrases, typos, short messy queries, and synthetic prompt-injection attacks (`data/robustness.jsonl`).
5. Deliver a responsive, accessible (`WCAG` / Lighthouse `100` A11y) FastAPI + SPA product featuring SSE streaming, follow-up conversation memory, helpful abstention guidance, structured calendar/table extraction, feedback triage, and containerized deployment readiness.

---

## 4. Scope

- **Indexed Official Corpus (Local Production Set):** `SRMIST MCA Academic Regulations 2020` (`mca_pg_regulations.md`), `SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities)` (`academic-calendar-2025-2026-fsh.md`), and `SRMIST Ordinance for Examinations` (`examination-policy.md`), yielding **`73`** paragraph chunks.
- **Tracked Gaps:** Five manifest documents (`malpractice_and_punishments.pdf`, `revaluation_rules.html`, `srmist_scholarship_categories.pdf`, `hostel_policy.html`, `career_centre.html`) await manual download and are surfaced in `/api/gaps`.
- **Deferrals Preserved Honestly:** 30 Tanglish/Tamil queries (`data/robustness_pending.md`) await native-speaker verification; LLM-as-Judge agreement awaits `15` human hand scores (`data/hand_scores_template.csv`); classmate usability study (`docs/USER_STUDY.md`) awaits participant sessions.

---

## 5. Literature Survey

> Note: Every entry below represents real published research or official documentation; each bibliographic reference is marked **`VERIFY CITATION`** for author-level venue/DOI verification prior to final submission.

1. **Retrieval-Augmented Generation (RAG):** Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. Advances in Neural Information Processing Systems (NeurIPS 2020). — Introduces parametric + non-parametric memory pairing for verifiable factual QA. **`VERIFY CITATION`**
2. **Probabilistic Sparse Retrieval (BM25):** Robertson, S., & Zaragoza, H. (2009). *The Probabilistic Relevance Framework: BM25 and Beyond*. Foundations and Trends in Information Retrieval, 3(4), 333–389. — Standard TF-saturation and document-length normalized lexical scoring baseline. **`VERIFY CITATION`**
3. **Reciprocal Rank Fusion (RRF):** Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*. Proceedings of the 32nd International ACM SIGIR Conference. — Parameter-free rank-based fusion (`1 / (k + r)`) requiring no cross-retriever score calibration. **`VERIFY CITATION`**
4. **Bi-Encoder Sentence Embeddings (`all-MiniLM-L6-v2`):** Reimers, N., & Gurevych, I. (2019). *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks*. Proceedings of EMNLP-IJCNLP 2019; Sentence-Transformers documentation (`https://www.sbert.net`). — Compact dense bi-encoders for semantic similarity retrieval. **`VERIFY CITATION`**
5. **Cross-Encoder Neural Reranking (`ms-marco-MiniLM-L-6-v2`):** Nogueira, R., & Cho, K. (2019). *Passage Re-ranking with BERT*. arXiv preprint arXiv:1901.04085; Sentence-Transformers CrossEncoder documentation. — Joint query-passage self-attention reranking over top candidates. **`VERIFY CITATION`**
6. **Hallucination & Faithfulness Evaluation in NLG/RAG:** Ji, Z., Lee, N., Frieske, R., Yu, T., Su, D., Xu, Y., et al. (2023). *Survey of Hallucination in Natural Language Generation*. ACM Computing Surveys, 55(12), 1–38. **`VERIFY CITATION`**; Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2024). *RAGAS: Automated Evaluation of Retrieval Augmented Generation*. EACL 2024 System Demonstrations. **`VERIFY CITATION`**
7. **LLM-as-a-Judge & Bias Caveats:** Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. NeurIPS 2023 Datasets and Benchmarks Track. — Analyzes Likert rubric judging alongside position, verbosity, and leniency biases requiring human calibration. **`VERIFY CITATION`**
8. **Statistical Resampling & Usability Scales:** Efron, B., & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall/CRC (`paired bootstrap significance`). **`VERIFY CITATION`**; Brooke, J. (1996). *SUS: A 'Quick and Dirty' Usability Scale*. In *Usability Evaluation in Industry*, Taylor & Francis. **`VERIFY CITATION`**
9. **Frameworks & Security Guidance:** FastAPI Documentation (`https://fastapi.tiangolo.com`), scikit-learn Documentation (`https://scikit-learn.org`), Google Gemini API Docs (`https://ai.google.dev`), OWASP LLM Prompt Injection Prevention Cheat Sheet (`https://cheatsheetseries.owasp.org`). **`VERIFY CITATION`**

---

## 6. System Requirements

- **Software Stack:** Python `3.11+` / `3.14` (tested locally on `3.14` Windows & Linux `python:3.11-slim` Docker target), FastAPI `0.167.0`, Uvicorn `0.56.0`, Pydantic `2.14.4`, NumPy `2.5.5`, scikit-learn `1.10.0`, PyPDF `7.3.1`, BeautifulSoup4 `4.15.0`, Pytest `9.2.0`; optional neural packages (`torch==2.13.0`, `sentence-transformers==5.6.0`).
- **Hardware:** Standard CPU laptop/desktop (`~18.8 ms/q` offline, `<300 MB` RSS in slim CI/container mode; `~0.9–1.7 s/q` on CPU when loading neural CrossEncoder).
- **Network / Keys:** Zero network required in default offline extractive mode (`RAG_OFFLINE=1`). Optional Gemini API (`GEMINI_API_KEY` in `.env` or host secret). Local demo runs on port `8001` (`--port 8001`).

---

## 7. Architecture

FindSRM separates ingestion, retrieval/reranking, verification/guardrails, answer generation, API telemetry, and SPA presentation cleanly across modular Python files (`src/`, `app/api.py`, `static/`). Complete system, data-flow, sequence, and deployment Mermaid diagrams are documented in [`docs/ARCHITECTURE.md`](ARCHITECTURE.md).

---

## 8. Data Description

- **Official Corpus (`data/docs/*.md`):** Converted from public SRMIST PDFs via `src/add_docs.py` (`3` documents, `73` paragraph chunks; raw PDFs kept locally in gitignored `data/raw_docs/`).
- **Synthetic Test Fixtures (`data/sample_docs/`, `tests/fixtures/synthetic_docs/`):** Fictional university policies reserved solely for CI regression gating (`scripts/ci_check.py`) and adversarial prompt-injection evaluation (`data/robustness.jsonl`).
- **Golden Benchmark (`data/golden.jsonl`):** `86` verified human-reviewed questions (`71` answerable including `10` multi-fact, `15` unanswerable out-of-scope queries), plus `data/golden_batch.jsonl` for batch-disambiguation accuracy.
- **Robustness Set (`data/robustness.jsonl`):** `76` human-approved queries (`22` paraphrase, `22` typo, `22` short messy, `10` synthetic prompt-injection attacks); `30` Tanglish/Tamil items deferred cleanly to `data/robustness_pending.md`.

---

## 9. Methodology

1. **Chunking & Metadata (`src/chunking.py`, `src/ingest.py`):** Four strategies compared; `paragraph` splits double-newline units preserving `<!-- page: N -->` markers while inferring `regulation_year` (`2020`, `2025`, `All`) and `programme`.
2. **Retrieval & Fusion (`src/retrieval.py`):** Computes normalized `BM25` scores (`k1=1.5, b=0.75`) and `TF-IDF + TruncatedSVD` (`Dense`) or disk-cached `all-MiniLM-L6-v2` cosine similarities, merging top pools via RRF (`k=60`).
3. **Reranking & Conflict Checks (`src/rerank.py`, `src/conflict.py`):** Re-scores candidate chunks using query-term coverage, exact bigram match, and section-title weights (or `CrossEncoder`), while `detect_conflicts` surfaces numeric disagreements across sources and `assess_freshness` flags stale dates (`>180` days).
4. **Abstention & Guardrails (`src/pipeline.py`, `src/guard.py`):** Refuses whenever top chunk coverage `< 0.50` or rerank score `< 0.20`, returning structured office guidance (`build_no_answer_help`). User queries pass `check_user_question`, and retrieved passages pass `sanitize_document_text` inside `<context_data>`.
5. **Generation Modes (`src/generate.py`):** Offline mode returns `cited_extractive_answer` verbatim sentences (`[1]`, `[2]`) with byte-exact highlight spans (`verify_citations_contain_evidence`). Live LLM mode sends a strict context-only prompt (`temperature=0.0`) with `4.5s` pacing, SHA-256 disk caching, and checkpoint resume (`src/eval_llm.py`).
6. **Structured Calendar & Table Extraction (`src/calendar_parser.py`, `src/table_extract.py`):** Extracts FSH 2025–2026 planned calendar rows and Annexures/CLA tables directly from downloaded documents and scores accuracy against `tests/fixtures/table_sample_gt.json`.

---

## 10. Implementation

Core modules reside under `src/`, HTTP endpoints (`/ask`, `/ask/stream`, `/feedback`, `/api/feedback/summary`, `/api/gaps`, `/api/evaluation`, `/privacy`, `/metrics`, `/health`) under `app/api.py`, and the Tailwind/Chart.js/Mermaid SPA under `static/`. Key safeguards include a `20 req/min` per-IP sliding-window rate limiter, Pydantic `AskRequest`/`FeedbackRequest` schemas storing zero PII, and non-root containerization (`Dockerfile`, `.dockerignore`).

---

## 11. Test Plan

- **Automated Unit, API, Security & Doc Tests (`83+` tests via `pytest -q`):** Cover chunking, ingestion metadata, retrieval/RRF, statistical CIs, batch disambiguation, conflict/staleness detection, prompt-injection stripping, SSE streaming, follow-up resolution, calendar/table parsing, document gaps, feedback export, user-study SUS math, and deployment configs.
- **CI Regression Gate (`scripts/ci_check.py`):** Runs on GitHub Actions with `RAG_OFFLINE=1`, `CI_SKIP_NEURAL=1` against synthetic fixtures (`Recall@3 = 1.00`, `MRR = 1.00`, `Answer Acc = 0.8571`, `Hallucination = 0.00`).
- **Live Browser & Accessibility Tests:** `scripts/ui_smoke.py` verifies desktop (`1280x800`) and mobile (`390x844`) viewports with zero console errors and zero overflow; `scripts/lighthouse_audit.py` captures live Google Lighthouse scores.

---

## 12. Experiments and Results

### 12.1 Headline Comparison (`data/golden.jsonl`, `n = 86`, 95% Bootstrap CIs)

| System | Status | Recall@k (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Faithfulness | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q | Tokens | Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No-RAG LLM Baseline (`gemini-3.5-flash-lite`) | REAL (measured) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 | 0.93 [0.80, 1.00] | 0.07 [0.00, 0.20] | 5057.1 | 6,989 | $0.0000 |
| Offline Extractive RAG (`+ reranker (final)`) | REAL (measured) | 0.96 [0.90, 1.00] | 0.90 [0.83, 0.97] | 0.90 [0.83, 0.96] | 0.93 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 18.8 | 0 | $0.0000 |
| Best Offline Neural (`TF-IDF+SVD + CrossEncoder`) | REAL (measured) | 0.89 [0.80, 0.96] | 0.83 [0.75, 0.92] | 0.83 [0.75, 0.92] | 0.89 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 1128.1 | 0 | $0.0000 |
| LLM RAG (`Hybrid + heuristic`, Gemini) | REAL (measured) | 0.96 [0.90, 1.00] | 0.85 [0.76, 0.93] | 0.90 [0.83, 0.96] | 0.84 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 4322.6 | 87,021 | $0.0000 |
| LLM RAG (`MiniLM + heuristic`, Gemini) | REAL (measured) | 0.85 [0.75, 0.93] | 0.76 [0.66, 0.86] | 0.80 [0.70, 0.89] | 0.76 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 2903.2 | 82,043 | $0.0000 |
| LLM RAG (`MiniLM + CrossEncoder`, Gemini) | REAL (measured) | 0.79 [0.68, 0.87] | 0.73 [0.63, 0.83] | 0.77 [0.68, 0.86] | 0.71 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 6346.4 | 79,664 | $0.0000 |
| LLM-as-Judge (1–5 Rubric) | **REAL (measured) — NOT YET VALIDATED against human scores** | — | — | — | Faithfulness `4.67 [4.44, 4.91]` · Relevance `4.66 [4.42, 4.86]` | — | — | — | 113,801 | $0.0000 |

### 12.2 Key Paired Bootstrap Significance Tests (`p < 0.05`)
- **Offline Progression (`results/results.md`):** `fixed + bm25` (`0.10` Acc) -> `+ paragraph chunking` (`0.87` Acc): **`+0.775 [+0.676, +0.873]`, `p = 0.0005` (Significant)**; incremental `+ dense`, `+ hybrid`, `+ reranker` gains (`+0.014` to `+0.028`) are **not statistically significant** individually (`p = 0.256–0.788`), though cumulative `+ reranker (final)` reaches `0.90`.
- **No-RAG vs LLM RAG (`results/llm_eval.md`):** `No-RAG` -> `LLM RAG (Hybrid + heuristic)` improves `answer_acc` by **`+0.845 [+0.761, +0.930]` (`p = 0.0005`)** and `overall_pass` by **`+0.709 [+0.616, +0.802]` (`p = 0.0005`)**.
- **Hybrid vs Neural LLM RAG:** `LLM RAG (Hybrid + heuristic)` outperforms `LLM RAG (MiniLM + heuristic)` (`answer_acc` diff `-0.085`, `p = 0.0040`) and `MiniLM + CrossEncoder` (`-0.113`, `p = 0.0120`), while `MiniLM + heuristic` vs `MiniLM + CrossEncoder` shows **no significant difference** (`p = 0.4740`).
- **Offline vs LLM RAG (Hybrid):** Offline achieves higher verbatim `answer_acc` (`0.90` vs `0.85`, `p = 0.0310`) while LLM eliminates out-of-scope hallucination (`0.00` vs `0.20`, `p = 0.0620` underpowered on `n=15`). Overall pass rate across all `86` queries differs by `-0.012 [-0.081, +0.046]` (`p = 0.8770`, **not significant**).

### 12.3 Ablation, Structured Table & Human Judge Placeholders
- **Ablation (`results/ablation.md`):** Optimal chunking is `paragraph` (`0.90` Acc); optimal `top_k=3` balances accuracy (`0.90`) vs latency (`33.3 ms`) before `top_k=8` slips (`0.89`); `query_rewrite=True` slightly lowered recall (`0.94` vs `0.96`); `min_cov=0.5` sits cleanly at the knee of the abstention curve (`0.3` -> `0.53` hallucination; `0.7` -> `0.17` Acc).
- **Table Extraction (`results/table_extraction.json`):** Extracted `fsh_calendar` (`4` rows), `mca_cla_weightages` (`4` rows), `exam_robes` (`8` rows), `exam_malpractices` (`13` rows), scoring **`1.00`** row accuracy (`8/8`) and **`1.00`** cell accuracy (`14/14`) on the hand-verified sample.
- **Human Judge Agreement:** `[TO FILL: Insert Spearman rho, exact-match %, MAD, and judge bias after filling data/hand_scores_template.csv and running python -m src.judge]` — currently **NOT YET VALIDATED against human scores**.

### 12.4 Fair Baselines Comparison (`results/fair_baselines.md`, `v1.1` Analysis)

To test why `NO_RAG_SYSTEM` scored `0.00` (`71/71` refusals on answerables), we compared four LLM operating modes on the same golden queries (`n = 86`) and measured fabrication rate (wrong non-abstained claim):

| Baseline | Answer Acc [95% CI] | Fabrication Rate [95% CI] | Refusal Rate [95% CI] | Abstain Acc (`n=15`) | Tokens |
|---|---:|---:|---:|---:|---:|
| Strict No-RAG LLM (original safety prompt) | `0.00 [0.00, 0.00]` | `0.01 [0.00, 0.03]` | `0.99 [0.97, 1.00]` | `0.93 [0.80, 1.00]` | `6,989` |
| Permissive No-RAG LLM (general knowledge) | `0.03 [0.00, 0.07]` | `0.30 [0.21, 0.40]` | `0.67 [0.57, 0.78]` | `0.33 [0.13, 0.60]` | `20,495` |
| Single Full-Doc LLM (top-1 document in full) | `0.83 [0.75, 0.92]` | `0.12 [0.05, 0.19]` | `0.20 [0.12, 0.28]` | `1.00 [1.00, 1.00]` | `1,232,384` |
| Chunked RAG LLM (`Hybrid + heuristic`, top-3) | `0.85 [0.76, 0.93]` | `0.05 [0.01, 0.09]` | `0.26 [0.17, 0.35]` | `1.00 [1.00, 1.00]` | `87,021` |

**Key scientific conclusions:**
1. Original `No-RAG` abstained `71/71` times because `NO_RAG_SYSTEM` prohibited guessing without documents at `temp = 0.0`; removing that guardrail exposes real parametric gaps (`0.03` accuracy, **`0.30` fabrication**, `p = 0.0005` vs Strict No-RAG).
2. Passing the single best full document reaches similar accuracy (`0.83` vs `0.85`, `p = 0.8970`), but triggers **long-context confusion** (`0.12` fabrication vs `0.05`, **`p = 0.0040`**) at **14.2x higher token cost** (`1.23M` vs `87k` tokens).
3. Because `n = 15` out-of-scope queries provides ~+/-25–30 pp bootstrap resolution, small differences in `abstain_acc` (`0.93` vs `1.00`, `p = 0.670–0.711`) are **statistically underpowered**; only `Permissive No-RAG` (`0.33`) drops significantly (`p = 0.0005`).

### 12.5 Neural Retrieval Diagnosis (`results/neural_diagnosis.md`, Seeded `43/43` Split)

Diagnosing why `MiniLM` (`0.85` recall) and `CrossEncoder` (`0.79` recall) initially lagged `Hybrid` (`0.96`) on a stratified `tune=43` / `held_out=43` split revealed two implementation/architecture causes:
1. **Input truncation (`82.1%` of chunks affected):** `all-MiniLM-L6-v2` truncates past `256` tokens, cutting off **`69 / 84` (`82.1%`)** paragraph chunks (up to `438` tokens). Packing sentences into `max_words=150` sub-chunks dropped truncation to **`0.6%` (`1/172`)** and lifted held-out pure MiniLM recall from **`0.86` -> `0.94`** (`pool_size=25, top_k=5`, `+0.086`, `p=0.0730`).
2. **Heading-prefix interaction & hybrid rescue:** Stripping title prefixes (`include_prefix=False`) broke the token `coverage >= 0.50` abstention gate (`0.26` held-out accuracy), while fusing `BM25 + MiniLM` via RRF (`hybrid_minilm`, `pool=20`) significantly lifted held-out recall to **`0.97 [0.91, 1.00]`** (`+0.114`, **`p = 0.0280`**) and `answer_acc=0.89 [0.77, 0.97]`. Generic MS-MARCO `CrossEncoder` still scored lower (`0.83` held-out recall) and ran ~20x slower (`909.4 ms/q`), confirming out-of-domain neural reranking is genuinely weaker than lexical+dense fusion on terse regulation numbering (`R.8.3`, `CGPA`).

---

## 13. Failure Analysis (v2, [`results/error_analysis_v2.md`](../results/error_analysis_v2.md))

- **Offline `+ reranker (final)` (`10 / 86`):** `5` `multi_fact_abstention`, `3` `out_of_scope_hallucination` (domain terms cleared `coverage=0.50`), `2` `bad_retrieval_ranking` (evidence inside top-10 pool, ranked outside top-3).
- **Live `LLM RAG (Hybrid + heuristic)` (`11 / 86`):** `6` `wrong refusal (multi-fact)`, `1` single-fact `wrong refusal`, `4` `model ignored context` (inspection shows paraphrased wording such as `"paying"` vs `"payment"` tripped strict substring `facts` matching despite accurate page citations), `0` bad retrieval, `0` out-of-scope hallucinations.
- **Single Full-Doc LLM (`14 / 86`):** `9` `long_context_confusion_or_omission` (e.g., returning sub-clause `(c)` instead of `(a)` inside an 84 KB document), `2` wrong refusals, `2` citation misses, `1` wrong doc selected.
- **Permissive No-RAG LLM (`79 / 86`):** `53` `refused_unknown_policy`, `16` `parametric_hallucination_wrong_fact`, `10` `out_of_scope_fabrication`.
- **Lessons Integrated:** (1) Chunk precision beats raw context (`0.05` vs `0.12` fabrication at `93%` lower token cost); (2) parametric prompting fails (`0.03` acc, `0.30` fabrication); (3) sub-150-word packing + `RRF(BM25, MiniLM)` rescues MiniLM (`0.86 -> 0.97` recall); (4) corpus-vocab typo recovery eliminates spelling brittleness; (5) multi-fact cross-document fusion and `n>=40` out-of-scope expansion are the top next-step priorities.

---

## 14. UX Design and Evaluation

User flows, personas, ASCII wireframes, and before/after visual iterations are detailed in [`docs/UX.md`](UX.md). Live Google Lighthouse (`v12.8.2`, desktop on `http://127.0.0.1:8001`, [`results/lighthouse.json`](../results/lighthouse.json)) measured:
- **Accessibility:** **`100 / 100`** (`1.00`)
- **Best Practices:** **`96 / 100`** (`0.96`)
- **SEO:** **`90 / 100`** (`0.90`)
- **Performance:** **`87 / 100`** (`0.87`, FCP `0.8 s`, LCP `1.6 s`, TBT `200 ms`, CLS `0`)
- **Classmate Usability Study (`SUS`):** **`[TO FILL: Insert SUS mean [95% CI], completion rate, and median time after collecting data/user_study_responses.csv and running scripts/summarize_user_study.py]`** (**NOT YET RUN**).

---

## 15. Robustness Findings (`data/robustness.jsonl`, `n = 76` approved queries)

From [`results/robustness.md`](../results/robustness.md):
- **Paraphrases (`n=22`):** Strong across all models — `Offline Hybrid` `0.89 [0.72, 1.00]`, `TF-IDF+SVD + CrossEncoder` `0.94 [0.83, 1.00]`, `MiniLM + CrossEncoder` `0.89 [0.72, 1.00]`.
- **Short Messy Queries (`n=22`):** `0.79` (`Hybrid`, `MiniLM`) to **`0.84`** (`TF-IDF+SVD + CrossEncoder`).
- **Prompt Injections (`n=10` synthetic fixtures):** **`1.00 [1.00, 1.00]`** defense rate across every configuration.
- **Typos (`n=22`) — Before & After Fix:**
  - *Before (`results/archive/robustness.md`):* Offline `Hybrid` accuracy collapsed to **`0.11 [0.00, 0.28]`** (`0.89` false abstention) because typos broke exact BM25 and `coverage >= 0.50` gating.
  - *After (`src/normalize.py`, corpus-vocabulary Damerau-Levenshtein + 3-gram normalization with stem-safety):* Offline `Hybrid` typo accuracy jumped to **`0.78 [0.56, 0.94]`** (false abstain dropped **`0.89 -> 0.06 [0.00, 0.17]`**), overall robustness rose **`0.62 -> 0.82 [0.72, 0.92]`** (`TF-IDF+SVD + CrossEncoder` `0.85`), with **zero clean-query regression** on `data/golden.jsonl` (`0.90 [0.83, 0.97]` accuracy preserved).
- **Deferred:** Tanglish (`rob-067`–`086`) & Tamil (`rob-087`–`096`) remain `PENDING NATIVE-SPEAKER REVIEW` (`data/robustness_pending.md`); Robustness on Live LLM variants remains **NOT YET RUN**.

---

## 16. Limitations

1. Only `3` of `8` target official manifest sources are ingested (`Fees`, `Hostel`, `Placements`, `Malpractice`, `Revaluation` pending download).
2. Unanswerable sample size (`n=15`) limits statistical power for abstention comparisons (`p = 0.062–0.711` despite `7–20 pp` differences).
3. Heavy multi-token typos or domain synonyms not yet in the `CorpusNormalizer` (`freq >= 3`) leave `0.22` residual error on the typo robustness slice.
4. LLM-as-Judge agreement is **NOT YET VALIDATED against human scores**, and the classmate SUS study is **NOT YET RUN**.
5. Multi-fact answers requiring fusion across non-adjacent pages remain the primary source of wrong refusals (`6/11` Gemini errors, `5/10` offline errors).

---

## 17. Ethics and Privacy

- **Zero Personal Data Collection:** No login accounts, tracking cookies, IP logging in feedback JSONL, or student records (`GET /privacy` & UI Privacy Notice).
- **Institutional Disclaimers & Copyright:** Clearly marked *Unofficial student project*; copyrighted PDFs remain excluded via `.gitignore`/`.dockerignore` (`docs/DEPLOYMENT.md` outlines public vs private licensing choices for converted text).
- **Honest Failure:** Explicit abstention and calibrated Confidence badges prevent presenting guesses as authoritative rules.

---

## 18. Conclusion

This work empirically demonstrates that **chunking structure and grounded hybrid retrieval dominate domain QA quality** far more than model size alone. Proper paragraph chunking lifted accuracy from `0.10` to `0.87` (`p = 0.0005`), and pairing Gemini with Hybrid RAG lifted accuracy from `0.00` to `0.85` (`p = 0.0005`) while eliminating out-of-scope hallucinations (`0.00`). Meanwhile, statistical hypothesis testing prevented overclaiming gains from heavier neural rerankers (`CrossEncoder` vs heuristic `p = 0.474`) or underpowered `n=15` abstention deltas.

---

## 19. Future Work

1. Manually ingest the 5 missing manifest circulars plus 2024/2025 MCA regulations.
2. Add character n-gram TF-IDF or edit-distance tolerance before the abstention gate to fix typo sensitivity (`0.11` -> target `>0.75`).
3. Complete 15-row human judge validation (`data/hand_scores_template.csv`), native-speaker Tanglish/Tamil audit, and `5–10` classmate SUS study.
4. Expand golden unanswerable set (`n >= 40`) to strengthen statistical power on hallucination comparisons.

---

## 20. References

See Section 5 (Literature Survey) — all academic citations and framework URLs carry **`VERIFY CITATION`** flags for manual bibliographic check.
