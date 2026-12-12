# FindSRM Ablation Study

_Generated: 2026-12-12 04:22:28 UTC | Golden: `data/golden.jsonl` (86 questions) | Default baseline: `{'chunking': 'paragraph', 'retriever': 'hybrid', 'rerank': True, 'top_k': 3, 'min_coverage': 0.5, 'min_score': 0.2, 'seed': 0, 'query_rewrite': False, 'cache_dir': 'data/cache'}`_

## Chunking Strategy

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| fixed (60/15) | 3 | 0.69 | 0.66 | 0.11 | 0.10 | 0.87 | 0.13 | 12.9±0.4 |
| paragraph | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 23.9±2.7 |
| sentence_window (3/1) | 3 | 0.96 | 0.90 | 0.83 | 0.85 | 0.80 | 0.20 | 18.6±0.9 |
| heading_aware (120/20) | 3 | 0.89 | 0.83 | 0.79 | 0.77 | 0.80 | 0.20 | 20.7±2.3 |

## Chunk Size & Overlap

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| fixed 40/10 | 3 | 0.48 | 0.46 | 0.06 | 0.04 | 0.87 | 0.13 | 34.5±10.0 |
| fixed 60/15 | 3 | 0.69 | 0.66 | 0.11 | 0.10 | 0.87 | 0.13 | 48.9±7.8 |
| fixed 100/25 | 3 | 0.90±0.01 | 0.82 | 0.21 | 0.21 | 0.80 | 0.20 | 35.2±10.4 |
| sentence 2/0 | 3 | 0.96±0.01 | 0.90 | 0.83 | 0.85 | 0.87 | 0.13 | 21.7±2.2 |
| sentence 3/1 | 3 | 0.96 | 0.90 | 0.83 | 0.85 | 0.80 | 0.20 | 20.7±0.2 |
| sentence 5/2 | 3 | 0.97 | 0.93 | 0.85 | 0.85 | 0.80 | 0.20 | 19.5±0.4 |
| heading 80/15 | 3 | 0.79 | 0.74 | 0.80 | 0.72 | 0.80 | 0.20 | 18.5±0.5 |
| heading 120/20 | 3 | 0.89 | 0.83 | 0.79 | 0.77 | 0.80 | 0.20 | 18.0±0.6 |

## Retriever

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| bm25 | 1 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 22.8 |
| dense (TF-IDF+SVD) | 3 | 0.97 | 0.93 | 0.87 | 0.90 | 0.80 | 0.20 | 22.4±1.6 |
| hybrid (RRF) | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 25.0±4.4 |

## Reranker

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| rerank=False | 3 | 0.96 | 0.90 | 0.89 | 0.90 | 0.80 | 0.20 | 21.3±2.1 |
| rerank=True | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 24.4±1.9 |

## Top-K Chunks

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| top_k=1 | 3 | 0.83 | 0.87 | 0.83 | 0.83 | 0.80 | 0.20 | 18.9±0.5 |
| top_k=3 | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 21.8±1.2 |
| top_k=5 | 3 | 1.00 | 0.93 | 0.90 | 0.93 | 0.80 | 0.20 | 25.3±0.7 |
| top_k=8 | 3 | 1.00 | 0.93 | 0.90 | 0.93 | 0.80 | 0.20 | 29.6±0.6 |

## Abstain Threshold (min_coverage)

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| min_cov=0.3 | 3 | 0.96 | 0.92 | 0.94 | 0.96 | 0.47 | 0.53 | 21.4±0.3 |
| min_cov=0.4 | 3 | 0.96 | 0.92 | 0.93 | 0.94 | 0.73 | 0.27 | 25.4±2.8 |
| min_cov=0.5 | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 22.8±1.2 |
| min_cov=0.6 | 3 | 0.96 | 0.92 | 0.62 | 0.63 | 0.80 | 0.20 | 20.9±2.0 |
| min_cov=0.7 | 3 | 0.96 | 0.92 | 0.15 | 0.17 | 0.93 | 0.07 | 18.0±0.4 |

## Query Rewriting

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| rewrite=False | 3 | 0.96 | 0.92 | 0.89 | 0.90 | 0.80 | 0.20 | 22.3±1.1 |
| rewrite=True | 3 | 0.93 | 0.91 | 0.87 | 0.87 | 0.80 | 0.20 | 22.4±1.9 |

## Offline vs Neural Embeddings & Cross-Encoder Reranker

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| TF-IDF+SVD + heuristic | 3 | 0.97 | 0.93 | 0.87 | 0.90 | 0.80 | 0.20 | 26.2±4.1 |
| MiniLM + heuristic | 1 | 0.85 | 0.85 | 0.79 | 0.80 | 0.87 | 0.13 | 763.6 |
| TF-IDF+SVD + CrossEncoder | 3 | 0.89 | 0.85 | 0.82 | 0.86 | 0.80 | 0.20 | 3696.9±679.0 |
| MiniLM + CrossEncoder | 1 | 0.79 | 0.79 | 0.75 | 0.77 | 0.87 | 0.13 | 2486.2 |
| Hybrid (BM25+MiniLM) + CrossEncoder | 1 | 0.85 | 0.83 | 0.79 | 0.83 | 0.80 | 0.20 | 2095.7 |
| LLM RAG (strict citations) | 0 | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN |
| No-RAG LLM Baseline | 0 | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN |
