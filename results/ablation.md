# FindSRM Ablation Study

_Generated: 2026-12-12 08:01:25 UTC | Golden: `data/golden.jsonl` (86 questions) | Default baseline: `{'chunking': 'paragraph', 'retriever': 'hybrid', 'rerank': True, 'top_k': 3, 'min_coverage': 0.5, 'min_score': 0.2, 'seed': 0, 'query_rewrite': False, 'cache_dir': 'data/cache'}`_

_Metrics report point estimates with 95% bootstrap confidence intervals `[low, high]` (`n=2,000` resamples)._

## Chunking Strategy

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| fixed (60/15) | 3 | 0.69 [0.58,0.79] | 0.66 [0.56,0.77] | 0.10 [0.04,0.17] | 0.08 [0.03,0.15] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 14.9±0.8 |
| paragraph | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 42.8±1.7 |
| sentence_window (3/1) | 3 | 0.96 [0.90,1.00] | 0.90 [0.84,0.95] | 0.83 [0.75,0.92] | 0.83 [0.75,0.92] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 23.6±1.9 |
| heading_aware (120/20) | 3 | 0.89 [0.80,0.96] | 0.83 [0.75,0.90] | 0.76 [0.66,0.86] | 0.70 [0.61,0.82] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 24.0±0.7 |

## Chunk Size & Overlap

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| fixed 40/10 | 3 | 0.48 [0.35,0.59] | 0.46 [0.35,0.56] | 0.04 [0.00,0.10] | 0.04 [0.00,0.10] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 15.8±0.8 |
| fixed 60/15 | 3 | 0.69 [0.58,0.79] | 0.66 [0.56,0.77] | 0.10 [0.04,0.17] | 0.08 [0.03,0.15] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 14.9±0.9 |
| fixed 100/25 | 3 | 0.90 [0.82,0.96] | 0.82 [0.74,0.89] | 0.20 [0.11,0.30] | 0.20 [0.11,0.30] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 15.3±0.2 |
| sentence 2/0 | 3 | 0.96 [0.93,1.00] | 0.90 [0.85,0.96] | 0.83 [0.75,0.92] | 0.83 [0.75,0.92] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 19.4±1.1 |
| sentence 3/1 | 3 | 0.96 [0.90,1.00] | 0.90 [0.84,0.95] | 0.83 [0.75,0.92] | 0.83 [0.75,0.92] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 21.8±0.8 |
| sentence 5/2 | 3 | 0.97 [0.93,1.00] | 0.93 [0.88,0.97] | 0.85 [0.76,0.93] | 0.85 [0.76,0.93] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 23.8±1.0 |
| heading 80/15 | 3 | 0.79 [0.69,0.87] | 0.74 [0.65,0.83] | 0.72 [0.61,0.82] | 0.63 [0.52,0.75] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 20.9±0.6 |
| heading 120/20 | 3 | 0.89 [0.80,0.96] | 0.83 [0.75,0.90] | 0.76 [0.66,0.86] | 0.70 [0.61,0.82] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 23.4±0.8 |

## Retriever

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| bm25 | 1 | 0.96 [0.90,1.00] | 0.92 [0.87,0.97] | 0.89 [0.82,0.96] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 33.3 |
| dense (TF-IDF+SVD) | 3 | 0.97 [0.93,1.00] | 0.93 [0.88,0.97] | 0.89 [0.80,0.96] | 0.89 [0.80,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 33.9±1.4 |
| hybrid (RRF) | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 35.3±1.2 |

## Reranker

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| rerank=False | 3 | 0.96 [0.90,1.00] | 0.90 [0.84,0.95] | 0.87 [0.80,0.94] | 0.89 [0.82,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 28.1±0.3 |
| rerank=True | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 34.7±0.7 |

## Top-K Chunks

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| top_k=1 | 3 | 0.83 [0.75,0.92] | 0.87 [0.79,0.94] | 0.85 [0.76,0.93] | 0.83 [0.75,0.92] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 25.4±0.8 |
| top_k=3 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 33.3±1.1 |
| top_k=5 | 3 | 1.00 [1.00,1.00] | 0.93 [0.88,0.97] | 0.90 [0.83,0.96] | 0.92 [0.85,0.97] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 43.1±0.4 |
| top_k=8 | 3 | 1.00 [1.00,1.00] | 0.93 [0.88,0.97] | 0.89 [0.82,0.96] | 0.89 [0.80,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 60.9±2.0 |

## Abstain Threshold (min_coverage)

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| min_cov=0.3 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.94 [0.89,0.99] | 0.94 [0.89,0.99] | 0.47 [0.20,0.73] | 0.53 [0.27,0.80] | 43.1±2.3 |
| min_cov=0.4 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.94 [0.89,0.99] | 0.94 [0.89,0.99] | 0.73 [0.53,0.93] | 0.27 [0.07,0.53] | 37.7±1.2 |
| min_cov=0.5 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 35.0±0.8 |
| min_cov=0.6 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.63 [0.52,0.75] | 0.63 [0.52,0.75] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 30.5±0.7 |
| min_cov=0.7 | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.17 [0.08,0.25] | 0.17 [0.08,0.27] | 0.93 [0.80,1.00] | 0.07 [0.00,0.20] | 22.1±0.5 |

## Query Rewriting

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| rewrite=False | 3 | 0.96 [0.90,1.00] | 0.92 [0.88,0.97] | 0.90 [0.83,0.97] | 0.90 [0.83,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 36.5±2.0 |
| rewrite=True | 3 | 0.94 [0.89,0.99] | 0.92 [0.86,0.96] | 0.89 [0.80,0.96] | 0.89 [0.82,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 36.7±1.9 |

## Offline vs Neural Embeddings & Cross-Encoder Reranker

| variant | seeds | recall_at_k | mrr | answer_acc | citation_acc | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| TF-IDF+SVD + heuristic | 1 | 0.97 [0.93,1.00] | 0.92 [0.88,0.97] | 0.89 [0.80,0.96] | 0.89 [0.80,0.96] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 43.4 |
| MiniLM + heuristic | 1 | 0.85 [0.75,0.93] | 0.85 [0.76,0.92] | 0.79 [0.69,0.87] | 0.80 [0.70,0.89] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 70.9 |
| TF-IDF+SVD + CrossEncoder | 1 | 0.89 [0.80,0.96] | 0.85 [0.79,0.92] | 0.83 [0.75,0.92] | 0.83 [0.75,0.92] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 1128.1 |
| MiniLM + CrossEncoder | 1 | 0.79 [0.68,0.87] | 0.79 [0.71,0.88] | 0.75 [0.65,0.85] | 0.76 [0.66,0.86] | 0.87 [0.67,1.00] | 0.13 [0.00,0.33] | 1212.0 |
| Hybrid (BM25+MiniLM) + CrossEncoder | 1 | 0.85 [0.76,0.93] | 0.83 [0.75,0.90] | 0.79 [0.69,0.87] | 0.80 [0.70,0.89] | 0.80 [0.60,1.00] | 0.20 [0.00,0.40] | 1251.9 |
| LLM RAG (strict citations) | 0 | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN |
| No-RAG LLM Baseline | 0 | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN |

## Paired Bootstrap Significance Comparisons

_Note on Sample Size: With 71 answerable and 15 unanswerable golden questions, large architectural jumps (e.g. fixed->paragraph chunking) are statistically significant, whereas smaller gains (e.g. hybrid->reranker or 1-question differences on n=15 unanswerable queries) often have 95% paired CIs crossing zero and are honestly marked **No**._

| Factor | Comparison | Metric | n | Delta | 95% Paired CI | p-value | Significant? | Note |
|---|---|---|---:|---:|---|---:|---|---|
| chunking_strategy | fixed (60/15) -> paragraph | recall_at_k | 71 | +0.268 | [+0.155, +0.380] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| chunking_strategy | fixed (60/15) -> paragraph | answer_acc | 71 | +0.803 | [+0.704, +0.901] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| chunking_strategy | fixed (60/15) -> paragraph | citation_acc | 71 | +0.817 | [+0.732, +0.901] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| retriever | bm25 -> hybrid (RRF) | recall_at_k | 71 | +0.000 | [+0.000, +0.000] | 1.0000 | No | Identical scores across all n=71 paired questions; not significant. |
| retriever | bm25 -> hybrid (RRF) | mrr | 71 | +0.005 | [+0.000, +0.014] | 0.7090 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| retriever | bm25 -> hybrid (RRF) | answer_acc | 71 | +0.014 | [+0.000, +0.042] | 0.7130 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| retriever | dense (TF-IDF+SVD) -> hybrid (RRF) | recall_at_k | 71 | -0.014 | [-0.042, +0.000] | 0.7210 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| retriever | dense (TF-IDF+SVD) -> hybrid (RRF) | mrr | 71 | -0.007 | [-0.028, +0.014] | 0.8270 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| retriever | dense (TF-IDF+SVD) -> hybrid (RRF) | answer_acc | 71 | +0.014 | [+0.000, +0.042] | 0.7440 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| reranker | rerank=False -> rerank=True | mrr | 71 | +0.028 | [-0.012, +0.070] | 0.1920 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| reranker | rerank=False -> rerank=True | answer_acc | 71 | +0.028 | [+0.000, +0.070] | 0.2560 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| reranker | rerank=False -> rerank=True | citation_acc | 71 | +0.014 | [+0.000, +0.042] | 0.7540 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| abstain_threshold | min_cov=0.3 -> min_cov=0.5 | answer_acc | 71 | -0.042 | [-0.099, +0.000] | 0.0890 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| abstain_threshold | min_cov=0.3 -> min_cov=0.5 | abstain_acc | 15 | +0.333 | [+0.133, +0.533] | 0.0050 | **Yes** | Significant at 95% CI (n=15 paired questions; CI excludes 0). |
| abstain_threshold | min_cov=0.3 -> min_cov=0.5 | hallucination | 15 | -0.333 | [-0.533, -0.133] | 0.0050 | **Yes** | Significant at 95% CI (n=15 paired questions; CI excludes 0). |
| abstain_threshold | min_cov=0.5 -> min_cov=0.7 | answer_acc | 71 | -0.732 | [-0.831, -0.634] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| abstain_threshold | min_cov=0.5 -> min_cov=0.7 | abstain_acc | 15 | +0.133 | [+0.000, +0.333] | 0.2450 | No | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| abstain_threshold | min_cov=0.5 -> min_cov=0.7 | hallucination | 15 | -0.133 | [-0.333, +0.000] | 0.2450 | No | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| neural_models | TF-IDF+SVD + heuristic -> MiniLM + heuristic | recall_at_k | 71 | -0.127 | [-0.225, -0.042] | 0.0020 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| neural_models | TF-IDF+SVD + heuristic -> MiniLM + heuristic | answer_acc | 71 | -0.099 | [-0.169, -0.042] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| neural_models | TF-IDF+SVD + heuristic -> MiniLM + heuristic | abstain_acc | 15 | +0.067 | [+0.000, +0.200] | 0.7130 | No | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| neural_models | TF-IDF+SVD + heuristic -> TF-IDF+SVD + CrossEncoder | recall_at_k | 71 | -0.085 | [-0.169, -0.014] | 0.0280 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| neural_models | TF-IDF+SVD + heuristic -> TF-IDF+SVD + CrossEncoder | mrr | 71 | -0.070 | [-0.148, +0.005] | 0.0730 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| neural_models | TF-IDF+SVD + heuristic -> TF-IDF+SVD + CrossEncoder | answer_acc | 71 | -0.056 | [-0.113, -0.014] | 0.0320 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |

## Abstain-Threshold Curve (Answer Rate vs. Hallucination Rate)

| threshold | answer_rate (95% CI) | answer_acc (95% CI) | abstain_acc | hallucination (95% CI) |
|---:|---|---|---:|---|
| 0.25 | 1.00 [1.00,1.00] | 0.94 [0.89,0.99] | 0.47 | 0.53 [0.27,0.80] |
| 0.30 | 1.00 [1.00,1.00] | 0.94 [0.87,0.99] | 0.47 | 0.53 [0.27,0.80] |
| 0.35 | 1.00 [1.00,1.00] | 0.94 [0.89,0.99] | 0.73 | 0.27 [0.07,0.47] |
| 0.40 | 0.99 [0.96,1.00] | 0.94 [0.89,0.99] | 0.73 | 0.27 [0.07,0.53] |
| 0.45 | 0.97 [0.93,1.00] | 0.93 [0.86,0.99] | 0.80 | 0.20 [0.00,0.40] |
| 0.50 | 0.93 [0.86,0.99] | 0.90 [0.83,0.96] | 0.80 | 0.20 [0.00,0.40] |
| 0.55 | 0.82 [0.73,0.90] | 0.79 [0.69,0.87] | 0.80 | 0.20 [0.00,0.40] |
| 0.60 | 0.65 [0.54,0.75] | 0.63 [0.52,0.75] | 0.80 | 0.20 [0.00,0.40] |
| 0.65 | 0.31 [0.21,0.42] | 0.30 [0.20,0.41] | 0.87 | 0.13 [0.00,0.33] |
| 0.70 | 0.17 [0.08,0.27] | 0.17 [0.08,0.27] | 0.93 | 0.07 [0.00,0.20] |
| 0.75 | 0.03 [0.00,0.07] | 0.03 [0.00,0.07] | 0.93 | 0.07 [0.00,0.20] |
| 0.80 | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] | 0.93 | 0.07 [0.00,0.20] |
