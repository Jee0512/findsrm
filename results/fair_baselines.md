# Fair LLM Baselines Analysis (Part 1, Item 1)

Generated: 2026-12-13 15:28:19 UTC

## Why Original No-RAG Scored 0.00
NO_RAG_SYSTEM explicitly warned 'Do not invent specific numbers or policies; if unsure, say exactly: I don't know.' At temperature=0.0 with zero retrieved context, the model obeyed the safety instruction and abstained on every answerable SRMIST question (71/71 refusals), resulting in 0.00 answer accuracy, 0.00 fabrication, and 1.00 out-of-scope abstention.

## Baseline Comparison (95% Bootstrap CIs)
| Baseline | Status | Done | Answer Acc [95% CI] | Fabrication Rate [95% CI] | Refusal Rate (All) [95% CI] | Abstain Acc (n_oos) [95% CI] | Tokens | Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Strict No-RAG LLM (original) | REAL (measured) | 86/86 | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.03] | 0.99 [0.97, 1.00] | 0.93 [0.80, 1.00] | 6,989 | $0.0000 |
| Permissive No-RAG LLM (general knowledge) | REAL (measured) | 86/86 | 0.03 [0.00, 0.07] | 0.30 [0.21, 0.40] | 0.67 [0.57, 0.78] | 0.33 [0.13, 0.60] | 20,495 | $0.0000 |
| Single Full-Doc LLM (top-1 document) | REAL (measured) | 86/86 | 0.83 [0.75, 0.92] | 0.12 [0.05, 0.19] | 0.20 [0.12, 0.28] | 1.00 [1.00, 1.00] | 1,232,384 | $0.0000 |
| Chunked RAG LLM (Hybrid + heuristic) | REAL (measured) | 86/86 | 0.85 [0.76, 0.93] | 0.05 [0.01, 0.09] | 0.26 [0.17, 0.35] | 1.00 [1.00, 1.00] | 87,021 | $0.0000 |

## Paired Bootstrap Significance Tests
With only n=15 out-of-scope questions, paired tests on abstain_acc / hallucination have wide 95% confidence intervals (~+/-20 to 30 pp); small differences on out-of-scope metrics are typically underpowered (p >= 0.05) unless one system fabricates heavily.

| From | To | Metric | N | Diff (To - From) | p-value | Significant (p<0.05)? |
|---|---|---|---:|---:|---:|---|
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | answer_acc | 71 | +0.0282 [+0.0000, +0.0704] | 0.2420 | no |
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | fabrication_rate | 86 | +0.2907 [+0.1977, +0.3837] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | refusal_rate | 86 | -0.3140 [-0.4070, -0.2209] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | abstain_acc | 15 | -0.6000 [-0.8000, -0.3333] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | hallucination | 15 | +0.6000 [+0.3333, +0.8667] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Permissive No-RAG LLM (general knowledge) | overall_pass | 86 | -0.0814 [-0.1628, -0.0116] | 0.0340 | YES |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | answer_acc | 71 | +0.8310 [+0.7324, +0.9014] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | fabrication_rate | 86 | +0.1047 [+0.0349, +0.1860] | 0.0020 | YES |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | refusal_rate | 86 | -0.7907 [-0.8721, -0.6977] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | abstain_acc | 15 | +0.0667 [+0.0000, +0.2000] | 0.7110 | no (underpowered or null) |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | hallucination | 15 | -0.0667 [-0.2000, +0.0000] | 0.7050 | no (underpowered or null) |
| Strict No-RAG LLM (original) | Single Full-Doc LLM (top-1 document) | overall_pass | 86 | +0.6744 [+0.5814, +0.7674] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | answer_acc | 71 | +0.8451 [+0.7606, +0.9296] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | fabrication_rate | 86 | +0.0349 [-0.0116, +0.0930] | 0.2480 | no |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | refusal_rate | 86 | -0.7326 [-0.8256, -0.6395] | 0.0005 | YES |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | abstain_acc | 15 | +0.0667 [+0.0000, +0.2000] | 0.6700 | no (underpowered or null) |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | hallucination | 15 | -0.0667 [-0.2000, +0.0000] | 0.7210 | no (underpowered or null) |
| Strict No-RAG LLM (original) | Chunked RAG LLM (Hybrid + heuristic) | overall_pass | 86 | +0.7093 [+0.6163, +0.8023] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | answer_acc | 71 | +0.8028 [+0.7042, +0.8873] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | fabrication_rate | 86 | -0.1860 [-0.3023, -0.0581] | 0.0070 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | refusal_rate | 86 | -0.4767 [-0.6279, -0.3256] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | abstain_acc | 15 | +0.6667 [+0.4000, +0.8667] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | hallucination | 15 | -0.6667 [-0.8667, -0.4000] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Single Full-Doc LLM (top-1 document) | overall_pass | 86 | +0.7558 [+0.6512, +0.8488] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | answer_acc | 71 | +0.8169 [+0.7183, +0.9014] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | fabrication_rate | 86 | -0.2558 [-0.3721, -0.1512] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | refusal_rate | 86 | -0.4186 [-0.5698, -0.2558] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | abstain_acc | 15 | +0.6667 [+0.4000, +0.8667] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | hallucination | 15 | -0.6667 [-0.8667, -0.4000] | 0.0005 | YES |
| Permissive No-RAG LLM (general knowledge) | Chunked RAG LLM (Hybrid + heuristic) | overall_pass | 86 | +0.7907 [+0.6977, +0.8721] | 0.0005 | YES |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | answer_acc | 71 | +0.0141 [-0.0845, +0.1127] | 0.8970 | no |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | fabrication_rate | 86 | -0.0698 [-0.1279, -0.0233] | 0.0040 | YES |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | refusal_rate | 86 | +0.0581 [-0.0116, +0.1279] | 0.1180 | no |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | abstain_acc | 15 | +0.0000 [+0.0000, +0.0000] | 1.0000 | no (underpowered or null) |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | hallucination | 15 | +0.0000 [+0.0000, +0.0000] | 1.0000 | no (underpowered or null) |
| Single Full-Doc LLM (top-1 document) | Chunked RAG LLM (Hybrid + heuristic) | overall_pass | 86 | +0.0349 [-0.0581, +0.1279] | 0.5380 | no |
