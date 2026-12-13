# Project Contributions & Scope Record

This file documents the engineering, evaluation, safety, UX, and documentation artifacts delivered in **FindSRM**, alongside explicit separation between completed machine/automated verification and pending human-only validation.

## Core Contributions Implemented & Verified

1. **Clean Ingestion & Metadata Pipeline (`src/add_docs.py`, `src/ingest.py`, `src/chunking.py`)**
   - Automated page-tagged Markdown extraction from official SRMIST PDFs without bundling raw copyrighted PDFs into git.
   - Automatic extraction of `regulation_year` (`2020`, `2025`, `All`) and `programme` (`MCA`, `UG/PG`, `All`) metadata plus four selectable chunking strategies (`fixed`, `paragraph`, `sentence_window`, `heading_aware`).

2. **Hybrid Retrieval, Reranking & Batch-Aware Routing (`src/retrieval.py`, `src/rerank.py`, `src/pipeline.py`)**
   - BM25 + TF-IDF SVD (`Dense`) + optional disk-cached `all-MiniLM-L6-v2` fused via Reciprocal Rank Fusion (`k=60`).
   - Deterministic heuristic coverage/bigram reranking and optional `CrossEncoder` reranking (`ms-marco-MiniLM-L-6-v2`), plus interactive batch clarification (`needs_batch`) when admission year affects the regulation.

3. **Safety Guardrails, Conflict Detection & Calendar/Table Parsing (`src/guard.py`, `src/conflict.py`, `src/calendar_parser.py`, `src/table_extract.py`)**
   - Query-override rejection (`check_user_question`) and passage instruction stripping (`sanitize_document_text`), achieving **1.00 `[1.00, 1.00]`** prompt-injection defense across 10 synthetic adversarial cases.
   - Numeric discrepancy comparison cards (`10 marks` vs `10%`), document staleness warnings (`180`-day default), structured FSH academic calendar schedule extraction (`4/4` rows), and downloadable PDF table extraction (`1.00` row and cell accuracy on 8 hand-verified rows / 14 cells).

4. **Statistical Benchmark Suite (`src/evaluate.py`, `src/ablation.py`, `src/eval_robustness.py`, `src/eval_llm.py`, `src/stats.py`)**
   - Built an 86-question golden evaluation set (`data/golden.jsonl`, 71 answerable + 15 unanswerable) and a 76-question approved robustness suite (`data/robustness.jsonl`, with 30 Tanglish/Tamil items cleanly deferred pending native-speaker review).
   - Ran full seeded bootstrap 95% confidence intervals (`n=2,000` resamples) and paired bootstrap significance tests across offline pipelines, neural models (`MiniLM`, `CrossEncoder`), and **370 live Gemini API calls** (`gemini-3.5-flash-lite`, `369,518` tokens, `$0.00` free-tier cost).

5. **Production-Ready Web SPA, Telemetry & Deployment Artifacts (`app/api.py`, `static/`, `Dockerfile`, `scripts/`)**
   - FastAPI backend with `/ask`, SSE `/ask/stream`, per-IP sliding-window rate limiting, anonymized `/api/feedback/summary`, `/api/gaps`, `/privacy`, `/metrics`, and `/health`.
   - Single-page Tailwind/Chart.js/Mermaid web app audited via headless Chrome (`0` console errors, `0` mobile overflow) and Google Lighthouse `12.8.2` (**100 / 100** Accessibility, **96 / 100** Best Practices, **90 / 100** SEO, **87 / 100** Performance).

## Items Strictly Reserved for Human Completion (Not Fabricated)
- Human–judge agreement validation in `data/hand_scores_template.csv` (**NOT YET VALIDATED against human scores**).
- Native-speaker review of 30 Tanglish/Tamil robustness queries (`data/robustness_pending.md`).
- Manual download of 5 remaining SRMIST documents listed in `data/docs_manifest.csv` (`Fees`, `Hostel`, `Placements`, `Malpractice`, `Revaluation`).
- Classmate SUS usability study (`docs/USER_STUDY.md`, **NOT YET RUN**).
- Final `docker build`/`run` check (Docker Desktop daemon stopped locally) and public/private hosting confirmation.
