# FindSRM Headline Comparison

_Generated: 2026-12-13 12:02:47 UTC | Model: `gemini-3.5-flash-lite`_

| System | Status | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| No-RAG LLM Baseline (no documents) | REAL (measured) | 0.00 | 0.00 | 0.00 | 0.00 | 0.93 | 0.07 | 5057.1 |
| Offline Extractive RAG (+ reranker (final)) | REAL (measured) | 0.96 | 0.92 | 0.90 | 0.90 | 0.80 | 0.20 | 18.8 |
| Best Offline Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 | 0.85 | 0.83 | 0.83 | 0.80 | 0.20 | 1128.1 |
| LLM RAG (Hybrid + heuristic) | REAL (measured) | 0.96 | 0.92 | 0.85 | 0.90 | 1.00 | 0.00 | 4322.6 |
| LLM RAG (MiniLM + heuristic) | REAL (measured) | 0.85 | 0.85 | 0.76 | 0.80 | 1.00 | 0.00 | 2903.2 |
| LLM RAG (MiniLM + CrossEncoder) | REAL (measured) | 0.79 | 0.79 | 0.73 | 0.77 | 1.00 | 0.00 | 6346.4 |
| LLM-as-Judge (1-5 faithfulness & relevance + human agreement) | **REAL (measured) — NOT YET VALIDATED against human scores** | — | — | — | — | — | — | — |
