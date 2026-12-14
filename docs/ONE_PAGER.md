# FindSRM — Technical Recruiter One-Pager

**Role Fit:** Applied AI / ML Engineer · RAG Systems · Evaluation & Trustworthy LLM Engineering  
**Repo:** `https://github.com/Jee0512/findsrm` | **Demo:** `[LIVE DEMO LINK]` _(run locally on `--port 8001`)_

---

## Problem

University students rely on scattered, multi-page PDF regulations (84 KB examination ordinances, batch-specific curriculum rules, and semester calendars) where wrong answers—incorrect attendance thresholds, stale schedules, or fabricated deadlines—carry direct academic consequences. Standard chatbots either hallucinate institutional policies when guessing from parametric weights or over-refuse when prompted conservatively, and off-the-shelf embedding benchmarks hide truncation bugs and spelling fragility.

---

## Method

FindSRM pairs an **offline-first hybrid RAG runtime** (`BM25 + TF-IDF+SVD` Reciprocal Rank Fusion + coverage/bigram heuristic reranking, `<20 ms/q`) with an optional **strictly grounded Gemini (`gemini-3.5-flash-lite`) generator** guarded by:
1. **Corpus-derived spell normalization** (`src/normalize.py`): frequency-filtered (`freq >= 3`) Damerau-Levenshtein + character 3-gram matching against indexed SRMIST terminology to fix typos without drifting clean domain terms.
2. **Dual-gate abstention & batch disambiguation** (`src/pipeline.py`): abstains cleanly (`"I don't know."`) with nearest-topic/office suggestions whenever term coverage (`<0.50`) or rerank score (`<0.20`) indicates out-of-scope queries, and checks cross-document numerical conflicts (`src/conflict.py`).
3. **Prompt-injection sanitization & statistical audit** (`src/guard.py`, `src/stats.py`, `src/eval_llm.py`): strips embedded instruction attacks from retrieved chunks before extraction or LLM calls, and evaluates every variant using 95% seeded bootstrap CIs (`n=2,000` resamples), paired bootstrap significance tests, held-out tuning splits (`seed=42`, `43/43`), and an interactive side-by-side Compare & Failure Inspector UI.

---

## 3 Key Results (`data/golden.jsonl` `n=86`, `data/robustness.jsonl` `n=76`)

1. **Chunking + Hybrid Grounding Beat Both No-RAG & Full-Document Context:**
   - Paragraph chunking + Hybrid RRF + Reranker reached **`0.90 [0.83, 0.97]`** Answer Acc and **`0.96 [0.90, 1.00]`** Recall@3 in **`19.5 ms/q`** (`$0`, offline), vs **`0.10`** Answer Acc for fixed-window BM25 (`p = 0.0005`).
   - Paired with `gemini-3.5-flash-lite`, **Chunked RAG** reached **`0.85 [0.76, 0.93]`** Answer Acc, **`1.00 [1.00, 1.00]`** out-of-scope abstention (`n=15`), and **`0.05 [0.01, 0.09]`** fabrication rate (`87,021` tokens) — beating **Permissive No-RAG** (`0.03` Acc, **`0.30`** fabrication, `p = 0.0005`) and **Single Full-Doc** (`0.83` Acc, **`0.12`** fabrication, `p = 0.0040`) while cutting tokens by **92.9%** (`1,232,384 -> 87,021`).
2. **Spell Normalizer Fixed Typo Fragility Without Clean Regression:**
   - Lifted Offline Hybrid typo Answer Acc (`n=22`) from **`0.11 [0.00, 0.28]` -> `0.78 [0.56, 0.94]`** (false abstentions dropped `0.89 -> 0.06`, overall robustness `0.62 -> 0.82 [0.72, 0.92]`) while keeping clean golden Answer Acc at **`0.90 [0.83, 0.97]`**. Prompt-injection defense scored **`1.00 [1.00, 1.00]`** (`n=10` synthetic).
3. **Interactive Engineering & Audited UX:**
   - Built FastAPI streaming SSE + `/compare` side-by-side mode + `"Why this answer"` chunk/threshold trace + Interactive Evaluation Failure Explorer with CSV export, achieving **100 / 100 Google Lighthouse Accessibility** (`89` Performance, `0` CLS).

---

## 3 Key Findings (Including Negative Results)

1. **Why MiniLM Underperformed (`82.1%` Chunk Truncation Diagnosis):** `all-MiniLM-L6-v2` silently truncated `69/84` (`82.1%`) unsplit paragraphs past 256 tokens. On a held-out split (`n=43`), packing sentences at `max_words=150` (`0.6%` truncation) + fusing `BM25 + MiniLM` via RRF significantly lifted recall from **`0.86 -> 0.97`** (`p = 0.0280`). However, stripping heading prefixes collapsed accuracy to `0.26` via the lexical abstention gate.
2. **Negative Result — Generic Neural CrossEncoder Hurt Both Accuracy & Speed:** MS-MARCO `CrossEncoder` scored worse than heuristic keyword+bigram reranking on clean held-out recall (`0.83` vs `0.97`) at ~45x higher latency (`909 ms/q` vs `~20 ms/q`) because pretrained web-QA models under-weight exact SRM regulation codes (`R.8.3`).
3. **Why Original No-RAG Scored `0.00` (and Metric Strictness):** `NO_RAG_SYSTEM` refused `71/71` answerables due to prompt caution at `temp=0.0`. Removing the caution revealed genuine zero parametric recall (`0.03` Acc, `0.30` fabrication). Separately, inspecting all `11/86` Gemini RAG errors showed `4` were faithful answers paraphrasing a keyword (`"paying"` vs `"payment"`).

---

## Limitations & Next Steps

- **Honest Gaps:** Only `3/8` manifest PDFs indexed (`5` circulars pending download); `n=15` out-of-scope queries underpowers subtle abstention comparisons; multi-fact queries spanning non-adjacent pages cause `6/11` Gemini errors; LLM-as-Judge (`4.67/5` faithfulness, `4.66/5` relevance) is **NOT YET VALIDATED against human scores**; classmate SUS study and LLM robustness are **NOT YET RUN**; `30` Tanglish/Tamil robustness queries await native-speaker review.
- **Next Steps:** Complete 15-row human judge calibration, ingest the remaining 5 official circulars, expand unanswerable benchmark (`n >= 40`), and run iterative query decomposition for cross-document multi-fact questions.
