# FindSRM Neural Retrieval & Cross-Encoder Diagnosis

_Generated: 2026-12-13 14:58:32 UTC | Fixed Stratified Split (seed=42): Tune n=43, Held-Out n=43_

## 1. Implementation Root-Cause Audit (Truncation)

- **Model limit (`all-MiniLM-L6-v2`):** `max_seq_length = 256` subword tokens.
- **Unsplit Paragraph Chunks (`84` chunks):** **`69` / `84` (82.1%) exceed 256 tokens** (max `438` tokens) — silently losing tail clauses.
- **Truncated Fix (`max_words=150, include_prefix=False` -> `172` chunks):** `1` truncated (**`0.6%`**, max `326` tokens).

## 2. Controlled Exploration on TUNE Split (n=43)

| Configuration | Recall@k | MRR | Answer Acc | Citation Acc | Abstain Acc | ms/q |
|---|---:|---:|---:|---:|---:|---:|
| baseline: MiniLM + heuristic (unsplit) | 0.81 | 0.78 | 0.72 | 0.72 | 0.86 | 44.6 |
| baseline: MiniLM + CrossEncoder (unsplit) | 0.75 | 0.75 | 0.69 | 0.69 | 0.86 | 824.4 |
| truncation_fix: max_words=150 + keep_prefix | 0.75 | 0.74 | 0.72 | 0.69 | 0.86 | 40.3 |
| truncation_fix + no_prefix (abstain impact) | 0.75 | 0.74 | 0.22 | 0.22 | 0.86 | 37.9 |
| truncation_fix + pool=25 + top_k=5 | 0.92 | 0.85 | 0.83 | 0.81 | 0.86 | 49.9 |
| truncation_fix + query_prefix | 0.75 | 0.72 | 0.72 | 0.69 | 0.86 | 43.0 |
| hybrid_minilm (RRF) + unsplit | 0.94 | 0.88 | 0.86 | 0.86 | 0.86 | 50.5 |
| weighted_minilm (alpha=0.50) + max_words=150 | 0.92 | 0.83 | 0.83 | 0.81 | 0.86 | 41.8 |
| weighted_minilm (alpha=0.65) + max_words=150 | 0.92 | 0.83 | 0.83 | 0.81 | 0.86 | 41.9 |
| hybrid_minilm + CrossEncoder (pool=20, max_words=150) | 0.89 | 0.86 | 0.86 | 0.83 | 0.86 | 1068.7 |

## 3. Untouched HELD-OUT Evaluation (n=43, 95% Bootstrap CIs)

| System | Recall@k (95% CI) | MRR (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Abstain Acc (95% CI) | ms/q |
|---|---|---|---|---|---|---:|
| Offline Reference: Hybrid (BM25 + TF-IDF SVD) + heuristic | 0.97 [0.91, 1.00] | 0.97 [0.91, 1.00] | 0.91 [0.80, 1.00] | 0.91 [0.80, 1.00] | 0.75 [0.38, 1.00] | 17.3 |
| Baseline Neural: MiniLM + heuristic (unsplit) | 0.86 [0.74, 0.97] | 0.90 [0.80, 0.99] | 0.83 [0.69, 0.94] | 0.86 [0.74, 0.97] | 0.88 [0.62, 1.00] | 42.6 |
| Baseline Neural: MiniLM + CrossEncoder (unsplit) | 0.83 [0.71, 0.94] | 0.83 [0.71, 0.93] | 0.80 [0.66, 0.91] | 0.83 [0.69, 0.94] | 0.88 [0.62, 1.00] | 909.4 |
| Tune-Selected Pure MiniLM (truncation_fix + pool=25 + top_k=5) | 0.94 [0.86, 1.00] | 0.93 [0.84, 1.00] | 0.83 [0.69, 0.94] | 0.83 [0.69, 0.94] | 0.88 [0.62, 1.00] | 42.7 |
| Tune-Selected Hybrid MiniLM (hybrid_minilm (RRF) + unsplit) | 0.97 [0.91, 1.00] | 0.97 [0.91, 1.00] | 0.89 [0.77, 0.97] | 0.91 [0.80, 1.00] | 0.75 [0.38, 1.00] | 50.3 |

## 4. Held-Out Paired Bootstrap Significance Tests

| Comparison | Metric | n | Delta | 95% CI | p-val | Sig? |
|---|---|---:|---:|---|---:|---|
| Baseline MiniLM -> Tune-Selected Pure MiniLM | `recall_at_k` | 35 | +0.086 | [+0.000, +0.200] | 0.0730 | no |
| Baseline MiniLM -> Tune-Selected Pure MiniLM | `answer_acc` | 35 | +0.000 | [-0.086, +0.086] | 1.0000 | no |
| Baseline MiniLM -> Tune-Selected Hybrid MiniLM | `recall_at_k` | 35 | +0.114 | [+0.029, +0.229] | 0.0280 | YES |
| Baseline MiniLM -> Tune-Selected Hybrid MiniLM | `answer_acc` | 35 | +0.057 | [+0.000, +0.143] | 0.2400 | no |
| Offline Hybrid Reference -> Tune-Selected Hybrid MiniLM | `recall_at_k` | 35 | +0.000 | [+0.000, +0.000] | 1.0000 | no |
| Offline Hybrid Reference -> Tune-Selected Hybrid MiniLM | `answer_acc` | 35 | -0.029 | [-0.086, +0.000] | 0.7840 | no |
