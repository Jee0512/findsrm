# FindSRM Stage 5 Headline Comparison

_Generated: 2026-12-12 04:22:28 UTC_

| System | Status | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Offline RAG (TF-IDF+SVD + heuristic) | REAL (measured) | 0.97 | 0.93 | 0.87 | 0.90 | 0.80 | 0.20 | 26.2 |
| Best Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 | 0.85 | 0.82 | 0.86 | 0.80 | 0.20 | 3696.9 |
| LLM RAG (strict [n] citations) | **NOT YET RUN** | — | — | — | — | — | — | — |
| No-RAG LLM Baseline (no documents) | **NOT YET RUN** | — | — | — | — | — | — | — |
| LLM-as-Judge (1-5 faithfulness & relevance + human agreement) | **NOT YET RUN** | — | — | — | — | — | — | — |
