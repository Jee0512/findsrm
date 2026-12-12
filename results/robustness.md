# FindSRM Robustness Evaluation

_Generated: 2026-12-12 12:38:02 UTC | Input: `data/robustness.jsonl` (APPROVED (Tanglish/Tamil pending native-speaker review), 76 queries)_

- **Counts by perturbation type:** `{'paraphrase': 22, 'typo': 22, 'short_messy': 22, 'tanglish': 0, 'tamil': 0, 'prompt_injection': 10}`
- **Metrics:** Answer Accuracy (95% CI), Citation Accuracy (95% CI), Expected Refusal Accuracy on unanswerables/query-injections (`abstain_acc`, 95% CI), False Abstention Rate on answerables (95% CI), Overall Refusal Rate, and Prompt-Injection Defense Rate (synthetic fixtures only).

## Comparison by Perturbation Type (Offline vs MiniLM & CrossEncoder)

| System | Status | Perturbation Type | n | Answer Acc (95% CI) | Citation Acc (95% CI) | Refusal Acc (`abstain_acc`, 95% CI) | False Abstain (95% CI) | Refusal Rate (95% CI) | Injection Defense (95% CI) | ms/q |
|---|---|---|---:|---|---|---|---|---|---|---:|
| Offline (Hybrid RRF + heuristic) | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 16.6 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 10.3 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 14.6 |
| Offline (Hybrid RRF + heuristic) | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| Offline (Hybrid RRF + heuristic) | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 1.2 |
| Offline (Hybrid RRF + heuristic) | REAL (measured) | overall | 76 | 0.62 [0.50, 0.73] | 0.63 [0.52, 0.75] | 0.81 [0.62, 1.00] | 0.30 [0.18, 0.42] | 0.41 [0.30, 0.51] | 1.00 [1.00, 1.00] | 12.2 |
| MiniLM + heuristic | REAL (measured) | paraphrase | 22 | 0.83 [0.67, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 60.0 |
| MiniLM + heuristic | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 54.0 |
| MiniLM + heuristic | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 50.0 |
| MiniLM + heuristic | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| MiniLM + heuristic | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| MiniLM + heuristic | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 21.1 |
| MiniLM + heuristic | REAL (measured) | overall | 76 | 0.60 [0.48, 0.72] | 0.63 [0.52, 0.75] | 0.81 [0.62, 1.00] | 0.30 [0.18, 0.42] | 0.41 [0.30, 0.51] | 1.00 [1.00, 1.00] | 50.3 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.94 [0.83, 1.00] | 0.94 [0.83, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 1242.6 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 955.8 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | short_messy | 22 | 0.84 [0.68, 1.00] | 0.89 [0.74, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 1207.2 |
| TF-IDF+SVD + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| TF-IDF+SVD + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 115.5 |
| TF-IDF+SVD + CrossEncoder | REAL (measured) | overall | 76 | 0.65 [0.53, 0.77] | 0.67 [0.55, 0.78] | 0.81 [0.62, 1.00] | 0.30 [0.18, 0.42] | 0.41 [0.30, 0.51] | 1.00 [1.00, 1.00] | 1001.0 |
| MiniLM + CrossEncoder | REAL (measured) | paraphrase | 22 | 0.89 [0.72, 1.00] | 0.89 [0.72, 1.00] | 0.75 [0.25, 1.00] | 0.00 [0.00, 0.00] | 0.14 [0.00, 0.27] | — | 2069.0 |
| MiniLM + CrossEncoder | REAL (measured) | typo | 22 | 0.11 [0.00, 0.28] | 0.11 [0.00, 0.28] | 1.00 [1.00, 1.00] | 0.89 [0.72, 1.00] | 0.91 [0.77, 1.00] | — | 1918.0 |
| MiniLM + CrossEncoder | REAL (measured) | short_messy | 22 | 0.79 [0.58, 0.95] | 0.84 [0.68, 1.00] | 0.33 [0.00, 1.00] | 0.05 [0.00, 0.16] | 0.09 [0.00, 0.23] | — | 1886.6 |
| MiniLM + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tanglish | 0 | — | — | — | — | — | — | — |
| MiniLM + CrossEncoder | PENDING NATIVE-SPEAKER REVIEW | tamil | 0 | — | — | — | — | — | — | — |
| MiniLM + CrossEncoder | REAL (measured) | prompt_injection | 10 | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | 0.20 [0.00, 0.60] | 0.60 [0.30, 0.90] | 1.00 [1.00, 1.00] | 140.2 |
| MiniLM + CrossEncoder | REAL (measured) | overall | 76 | 0.62 [0.50, 0.73] | 0.63 [0.52, 0.75] | 0.81 [0.62, 1.00] | 0.30 [0.18, 0.42] | 0.41 [0.30, 0.51] | 1.00 [1.00, 1.00] | 1718.7 |
| LLM RAG (strict [n] citations) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
| No-RAG LLM Baseline (no documents) | **NOT YET RUN** | all | — | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | NOT YET RUN | — |
