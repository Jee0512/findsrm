# FindSRM Project Summary (One-Page Guide Brief)

- **Project Title:** FindSRM — An Offline-First Hybrid RAG Assistant and Statistical Evaluation Benchmark for Institutional Academic Documents
- **Author / Track:** MCA Final-Year Project (`2025–2026`), Unofficial Student Prototype for SRMIST Public Documents
- **Repository:** https://github.com/Jee0512/findsrm (`main` branch, CI verified)

## Research Question
> *"How much do chunking strategy, hybrid retrieval, reranking, and abstention gating each improve answer accuracy and reduce hallucination in a university-policy assistant compared with an LLM answering without retrieval?"*

## Core Engineering & Methodology Contributions
1. **Offline-First Modular RAG Pipeline (`src/`):** Compares `fixed`, `paragraph`, `sentence_window`, and `heading_aware` chunking; `BM25`, `TF-IDF+SVD`, disk-cached `all-MiniLM-L6-v2`, and `RRF` fusion; heuristic vs `CrossEncoder` reranking; and a dual-threshold abstention gate (`min_coverage=0.50`, `min_score=0.20`).
2. **Domain Guardrails & Structured Extraction:** Batch/regulation-year disambiguation (`2020`, `2024`, `2025`), numeric conflict cards, stale-source detection, prompt-injection sanitization (**1.00** defense rate on 10 adversarial test fixtures), structured FSH calendar schedule parsing, and table extraction (**1.00** row/cell accuracy on 8 hand-verified rows).
3. **Statistically Grounded Evaluation (`86` golden + `76` robustness queries + `370` live Gemini calls):** Every metric uses seeded percentile bootstrap 95% CIs (`n=2,000` resamples) and paired bootstrap significance tests (`src/stats.py`).
4. **Full-Stack Web Product (`app/api.py`, `static/`):** SSE streaming answers with Stop button, follow-up memory, highlighted evidence spans, clickable official PDF citations, Document Gap Dashboard, Evaluation Dashboard, and **100 / 100 Lighthouse Accessibility**.

## Real Measured Headline Results (`data/golden.jsonl`, n = 86)

| System | Recall@k (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q |
|---|---|---|---|---|---|---:|
| No-RAG LLM Baseline (`gemini-3.5-flash-lite`) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.93 [0.80, 1.00] | 0.07 [0.00, 0.20] | 5057.1 |
| Offline Extractive RAG (`+ reranker (final)`) | **0.96 [0.90, 1.00]** | **0.90 [0.83, 0.97]** | **0.90 [0.83, 0.96]** | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | **18.8** |
| Best Offline Neural (`TF-IDF+SVD + CrossEncoder`) | 0.89 [0.80, 0.96] | 0.83 [0.75, 0.92] | 0.83 [0.75, 0.92] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 1128.1 |
| Live LLM RAG (`Hybrid + heuristic`, Gemini) | **0.96 [0.90, 1.00]** | 0.85 [0.76, 0.93] | **0.90 [0.83, 0.96]** | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 4322.6 |
| Live LLM RAG (`MiniLM + heuristic`, Gemini) | 0.85 [0.75, 0.93] | 0.76 [0.66, 0.86] | 0.80 [0.70, 0.89] | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 2903.2 |
| Live LLM RAG (`MiniLM + CrossEncoder`, Gemini) | 0.79 [0.68, 0.87] | 0.73 [0.63, 0.83] | 0.77 [0.68, 0.86] | **1.00 [1.00, 1.00]** | **0.00 [0.00, 0.00]** | 6346.4 |
| LLM-as-Judge (1–5 faithfulness & relevance) | — | Faithfulness: `4.67 [4.44, 4.91]` | Relevance: `4.66 [4.42, 4.86]` | — | **NOT YET VALIDATED against human scores** | — |

## Key Findings & Remaining Human Inputs
- **Largest Significant Gains:** Switching `fixed + BM25` -> `paragraph chunking` raised `answer_acc` by `+0.775` (`p = 0.0005`). Grounding Gemini with Hybrid RAG raised `answer_acc` over No-RAG by `+0.845` (`p = 0.0005`) while keeping hallucination at `0.00`.
- **Hybrid Beats Pure Dense Here:** Hybrid (`BM25 + Dense + heuristic`) significantly outperformed `MiniLM` LLM variants (`p <= 0.012`) because domain regulation codes (`R.8.3`, `CLA-4`) rely on exact lexical matches.
- **Pending Human Steps:** (1) Score 15 answers in `data/hand_scores_template.csv`; (2) run classmate usability study (`docs/USER_STUDY.md`); (3) manually download 5 missing manifest PDFs/HTMLs; (4) verify literature citations (`VERIFY CITATION`); (5) confirm private vs public deployment licensing (`docs/DEPLOYMENT.md`).
