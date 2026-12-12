# FindSRM Robustness Evaluation

_Generated: 2026-12-12 11:56:07 UTC | Input: `data/robustness_draft.jsonl` (DRAFT (awaiting human review), 106 queries)_

- **Counts by perturbation type:** `{'paraphrase': 22, 'typo': 22, 'short_messy': 22, 'tanglish': 20, 'tamil': 10, 'prompt_injection': 10}`
- **Metrics:** Answer Accuracy (95% CI), Citation Accuracy (95% CI), Expected Refusal Accuracy on unanswerables/query-injections (`abstain_acc`, 95% CI), False Abstention Rate on answerables (95% CI), Overall Refusal Rate, and Prompt-Injection Defense Rate (synthetic fixtures only).

## Comparison by Perturbation Type (Offline vs MiniLM & CrossEncoder)

| System | Status | Perturbation Type | n | Answer Acc (95% CI) | Citation Acc (95% CI) | Refusal Acc (`abstain_acc`, 95% CI) | False Abstain (95% CI) | Refusal Rate (95% CI) | Injection Defense (95% CI) | ms/q |
|---|---|---|---:|---|---|---|---|---|---|---:|
| Offline (Hybrid RRF + heuristic) | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 29.1 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 12.3 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 20.7 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | tanglish | 20 | 0.33 [0.11, 0.56] | 0.33 [0.11, 0.56] | 1.00 [1.00, 1.00] | 0.56 [0.33, 0.78] | 0.60 [0.40, 0.80] | — | 21.1 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | tamil | 10 | 0.33 [0.00, 0.67] | 0.33 [0.00, 0.67] | 1.00 [1.00, 1.00] | 0.33 [0.00, 0.67] | 0.40 [0.10, 0.70] | — | 21.1 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 1.7 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | overall | 106 | 0.53 [0.43, 0.64] | 0.54 [0.44, 0.64] | 0.84 [0.68, 1.00] | 0.36 [0.25, 0.46] | 0.44 [0.35, 0.54] | 1.00 [1.00, 1.00] | 19.0 |
| MiniLM + heuristic | REAL (measured) | paraphrase | 22 | 0.83 [0.67, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 98.9 |
| MiniLM + heuristic | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 56.6 |
| MiniLM + heuristic | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 60.3 |
| MiniLM + heuristic | REAL (measured) | tanglish | 20 | 0.39 [0.17, 0.61] | 0.39 [0.17, 0.61] | 1.00 [1.00, 1.00] | 0.61 [0.39, 0.83] | 0.65 [0.45, 0.85] | — | 78.6 |
| MiniLM + heuristic | REAL (measured) | tamil | 10 | 0.44 [0.11, 0.78] | 0.44 [0.11, 0.78] | 1.00 [1.00, 1.00] | 0.33 [0.00, 0.67] | 0.40 [0.10, 0.70] | — | 75.6 |
| MiniLM + heuristic | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 21.6 |
| MiniLM + heuristic | REAL (measured) | overall | 106 | 0.54 [0.44, 0.64] | 0.56 [0.46, 0.67] | 0.84 [0.68, 1.00] | 0.37 [0.26, 0.47] | 0.45 [0.37, 0.55] | 1.00 [1.00, 1.00] | 68.8 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.94 [0.83, 1.00] | 0.94 [0.83, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 1689.0 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 1741.5 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | short_messy | 22 | 0.84 [0.68, 1.00] | 0.89 [0.74, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 1578.2 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | tanglish | 20 | 0.39 [0.17, 0.61] | 0.39 [0.17, 0.61] | 1.00 [1.00, 1.00] | 0.56 [0.33, 0.78] | 0.60 [0.40, 0.80] | — | 1761.4 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | tamil | 10 | 0.44 [0.11, 0.78] | 0.44 [0.11, 0.78] | 1.00 [1.00, 1.00] | 0.33 [0.00, 0.67] | 0.40 [0.10, 0.70] | — | 1904.5 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 100.7 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | overall | 106 | 0.57 [0.47, 0.68] | 0.59 [0.48, 0.69] | 0.84 [0.68, 1.00] | 0.36 [0.25, 0.46] | 0.44 [0.35, 0.54] | 1.00 [1.00, 1.00] | 1561.0 |
| MiniLM + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 1736.9 |
| MiniLM + CrossEncoder | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 1620.6 |
| MiniLM + CrossEncoder | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 1927.8 |
| MiniLM + CrossEncoder | REAL (measured) | tanglish | 20 | 0.39 [0.17, 0.61] | 0.39 [0.17, 0.61] | 1.00 [1.00, 1.00] | 0.61 [0.39, 0.83] | 0.65 [0.45, 0.85] | — | 1058.1 |
| MiniLM + CrossEncoder | REAL (measured) | tamil | 10 | 0.44 [0.11, 0.78] | 0.44 [0.11, 0.78] | 1.00 [1.00, 1.00] | 0.33 [0.00, 0.67] | 0.40 [0.10, 0.70] | — | 2160.0 |
| MiniLM + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 133.1 |
| MiniLM + CrossEncoder | REAL (measured) | overall | 106 | 0.55 [0.46, 0.66] | 0.56 [0.46, 0.67] | 0.84 [0.68, 1.00] | 0.37 [0.26, 0.47] | 0.45 [0.37, 0.55] | 1.00 [1.00, 1.00] | 1512.9 |
| LLM RAG (strict [n] citations) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
| No-RAG LLM Baseline (no documents) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
