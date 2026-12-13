# FindSRM Robustness Evaluation

_Generated: 2026-12-13 14:46:44 UTC | Input: `data/robustness.jsonl` (APPROVED (Tanglish/Tamil pending native-speaker review), 76 queries)_

- **Counts by perturbation type:** `{'paraphrase': 22, 'typo': 22, 'short_messy': 22, 'tanglish': 0, 'tamil': 0, 'prompt_injection': 10}`
- **Metrics:** Answer Accuracy (95% CI), Citation Accuracy (95% CI), Expected Refusal Accuracy on unanswerables/query-injections (`abstain_acc`, 95% CI), False Abstention Rate on answerables (95% CI), Overall Refusal Rate, and Prompt-Injection Defense Rate (synthetic fixtures only).

## Comparison by Perturbation Type (Offline vs MiniLM & CrossEncoder)

| System | Status | Perturbation Type | n | Answer Acc (95% CI) | Citation Acc (95% CI) | Refusal Acc (`abstain_acc`, 95% CI) | False Abstain (95% CI) | Refusal Rate (95% CI) | Injection Defense (95% CI) | ms/q |
|---|---|---|---:|---|---|---|---|---|---|---:|
| Offline (Hybrid RRF + heuristic) | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 19.8 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | typo | 22 | 0.78 [0.56, 0.94] | 0.78 [0.56, 0.94] | 1.00 [1.00, 1.00] | 0.06 [0.00, 0.17] | 0.23 [0.05, 0.41] | — | 18.5 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 17.8 |
| Offline (Hybrid RRF + heuristic) | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| Offline (Hybrid RRF + heuristic) | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 1.2 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | overall | 76 | 0.82 [0.72, 0.92] | 0.83 [0.73, 0.92] | 0.81 [0.62, 1.00] | 0.05 [0.00, 0.12] | 0.21 [0.12, 0.30] | 1.00 [1.00, 1.00] | 16.4 |
| MiniLM + heuristic | REAL (measured) | paraphrase | 22 | 0.83 [0.67, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 47.2 |
| MiniLM + heuristic | REAL (measured) | typo | 22 | 0.78 [0.56, 0.94] | 0.83 [0.67, 1.00] | 1.00 [1.00, 1.00] | 0.06 [0.00, 0.17] | 0.23 [0.05, 0.41] | — | 41.1 |
| MiniLM + heuristic | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 35.9 |
| MiniLM + heuristic | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| MiniLM + heuristic | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| MiniLM + heuristic | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 11.2 |
| MiniLM + heuristic | REAL (measured) | overall | 76 | 0.80 [0.70, 0.90] | 0.85 [0.77, 0.93] | 0.81 [0.62, 1.00] | 0.05 [0.00, 0.12] | 0.21 [0.12, 0.30] | 1.00 [1.00, 1.00] | 37.4 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.94 [0.83, 1.00] | 0.94 [0.83, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 746.4 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | typo | 22 | 0.78 [0.56, 0.94] | 0.83 [0.67, 1.00] | 1.00 [1.00, 1.00] | 0.06 [0.00, 0.17] | 0.23 [0.05, 0.41] | — | 730.8 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | short_messy | 22 | 0.84 [0.68, 1.00] | 0.89 [0.74, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 821.8 |
| TF-IDF+SVD + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| TF-IDF+SVD + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 50.2 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | overall | 76 | 0.85 [0.75, 0.93] | 0.88 [0.80, 0.95] | 0.81 [0.62, 1.00] | 0.05 [0.00, 0.12] | 0.21 [0.12, 0.30] | 1.00 [1.00, 1.00] | 672.1 |
| MiniLM + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 917.3 |
| MiniLM + CrossEncoder | REAL (measured) | typo | 22 | 0.78 [0.56, 0.94] | 0.83 [0.67, 1.00] | 1.00 [1.00, 1.00] | 0.06 [0.00, 0.17] | 0.23 [0.05, 0.41] | — | 834.0 |
| MiniLM + CrossEncoder | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 792.1 |
| MiniLM + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| MiniLM + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| MiniLM + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 51.9 |
| MiniLM + CrossEncoder | REAL (measured) | overall | 76 | 0.82 [0.72, 0.92] | 0.85 [0.77, 0.93] | 0.81 [0.62, 1.00] | 0.05 [0.00, 0.12] | 0.21 [0.12, 0.30] | 1.00 [1.00, 1.00] | 743.1 |
| LLM RAG (strict [n] citations) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
| No-RAG LLM Baseline (no documents) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
