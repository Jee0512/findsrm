# FindSRM Headline Comparison

_Generated: 2026-12-12 14:43:01 UTC | Model: `gemini-3.5-flash-lite`_

| System | Status | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| No-RAG LLM Baseline (no documents) | REAL (measured) | 0.00 | 0.00 | 0.00 | 0.00 | 0.93 | 0.07 | 5057.1 |
| Offline Extractive RAG (+ reranker (final)) | REAL (measured) | 0.96 | 0.92 | 0.90 | 0.90 | 0.80 | 0.20 | 35.5 |
| Best Offline Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 | 0.85 | 0.83 | 0.83 | 0.80 | 0.20 | 1128.1 |
| LLM RAG (Hybrid + heuristic) | REAL (measured) | 0.96 | 0.92 | 0.85 | 0.90 | 1.00 | 0.00 | 4322.6 |
| LLM RAG (MiniLM + heuristic) | **NOT YET RUN** | — | — | — | — | — | — | — |
| LLM RAG (MiniLM + CrossEncoder) | **NOT YET RUN** | — | — | — | — | — | — | — |
| LLM-as-Judge (1-5 faithfulness & relevance + human agreement) | **REAL (measured) — Agreement NOT YET VALIDATED** | — | — | — | — | — | — | — |
