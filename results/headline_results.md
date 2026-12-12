# FindSRM Stage 5 Headline Comparison

_Generated: 2026-12-12 08:01:25 UTC_

| System | Status | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Offline RAG (TF-IDF+SVD + heuristic) | REAL (measured) | 0.97 | 0.92 | 0.89 | 0.89 | 0.80 | 0.20 | 43.4 |
| Best Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 | 0.85 | 0.83 | 0.83 | 0.80 | 0.20 | 1128.1 |
| LLM RAG (strict [n] citations) | **NOT YET RUN** | — | — | — | — | — | — | — |
| No-RAG LLM Baseline (no documents) | **NOT YET RUN** | — | — | — | — | — | — | — |
| LLM-as-Judge (1-5 faithfulness & relevance + human agreement) | **NOT YET RUN** | — | — | — | — | — | — | — |
