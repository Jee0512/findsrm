# FindSRM Live LLM Evaluation Report

_Generated: 2026-12-13 06:01:09 UTC_

**LLM run note:** provider=`gemini`, model=`gemini-3.5-flash-lite`, date=`2026-12-13 06:01:09 UTC`, settings=`temperature=0.0, min_interval_s=4.5, max_retries=3`, calls_used=`370`, total_tokens=`369,518`, cost=`$0.000000`.

- **Judge Validation Status:** **NOT YET VALIDATED against human scores** — NOT YET VALIDATED against human scores (hand-score template kept at data/hand_scores_template.csv).
- **Rate Limits Hit:** None

## Headline Comparison (95% Bootstrap CIs)

| System | Status | Recall@k (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Faithfulness | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q | Tokens | Cost |
|---|---|---|---|---|---|---|---|---|---|---:|
| No-RAG LLM Baseline (no documents) | REAL (measured) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 | 0.93 [0.80, 1.00] | 0.07 [0.00, 0.20] | 5057.1 | 6,989 | $0.0000 |
| Offline Extractive RAG (+ reranker (final)) | REAL (measured) | 0.96 [0.90, 1.00] | 0.90 [0.83, 0.97] | 0.90 [0.83, 0.96] | 0.93 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 35.6 | 0 | $0.0000 |
| Best Offline Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 [0.80, 0.96] | 0.83 [0.75, 0.92] | 0.83 [0.75, 0.92] | 0.89 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 1128.1 | 0 | $0.0000 |
| LLM RAG (Hybrid + heuristic) | REAL (measured) | 0.96 [0.90, 1.00] | 0.85 [0.76, 0.93] | 0.90 [0.83, 0.96] | 0.84 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 4322.6 | 87,021 | $0.0000 |
| LLM RAG (MiniLM + heuristic) | REAL (measured) | 0.85 [0.75, 0.93] | 0.76 [0.66, 0.86] | 0.80 [0.70, 0.89] | 0.76 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 2903.2 | 82,043 | $0.0000 |
| LLM RAG (MiniLM + CrossEncoder) | REAL (measured) | 0.79 [0.68, 0.87] | 0.73 [0.63, 0.83] | 0.77 [0.68, 0.86] | 0.71 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 6346.4 | 79,664 | $0.0000 |

## LLM-as-Judge (1–5 Rubric)

- **Faithfulness (1–5):** 4.67 [4.44, 4.91]
- **Relevance (1–5):** 4.66 [4.42, 4.86]
- **Human Agreement:** **NOT YET VALIDATED against human scores** (template kept at `data/hand_scores_template.csv`)

## Statistical Significance (Paired Bootstrap, 95% CI)

| From | To | Metric | n | Delta (To - From) | 95% Paired CI | p-value | Significant? | Note |
|---|---|---|---:|---:|---|---:|---|---|
| No-RAG LLM Baseline (no documents) | LLM RAG (Hybrid + heuristic) | `answer_acc` | 71 | +0.845 | [+0.761, +0.930] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| No-RAG LLM Baseline (no documents) | LLM RAG (Hybrid + heuristic) | `abstain_acc` | 15 | +0.067 | [+0.000, +0.200] | 0.6870 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (Hybrid + heuristic) | `hallucination` | 15 | -0.067 | [-0.200, +0.000] | 0.6840 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (Hybrid + heuristic) | `overall_pass` | 86 | +0.709 | [+0.616, +0.802] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + heuristic) | `answer_acc` | 71 | +0.761 | [+0.662, +0.859] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + heuristic) | `abstain_acc` | 15 | +0.067 | [+0.000, +0.200] | 0.7360 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + heuristic) | `hallucination` | 15 | -0.067 | [-0.200, +0.000] | 0.6950 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + heuristic) | `overall_pass` | 86 | +0.639 | [+0.535, +0.733] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + CrossEncoder) | `answer_acc` | 71 | +0.732 | [+0.620, +0.831] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + CrossEncoder) | `abstain_acc` | 15 | +0.067 | [+0.000, +0.200] | 0.7090 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + CrossEncoder) | `hallucination` | 15 | -0.067 | [-0.200, +0.000] | 0.7200 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| No-RAG LLM Baseline (no documents) | LLM RAG (MiniLM + CrossEncoder) | `overall_pass` | 86 | +0.616 | [+0.512, +0.721] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `recall_at_k` | 71 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=71 paired questions; not significant. |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `answer_acc` | 71 | -0.056 | [-0.113, -0.014] | 0.0310 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `citation_acc` | 71 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=71 paired questions; not significant. |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `faithfulness` | 71 | -0.092 | [-0.136, -0.062] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `abstain_acc` | 15 | +0.200 | [+0.000, +0.400] | 0.0780 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `hallucination` | 15 | -0.200 | [-0.400, +0.000] | 0.0620 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (Hybrid + heuristic) | `overall_pass` | 86 | -0.012 | [-0.081, +0.046] | 0.8770 | no | Not significant (95% CI includes 0 over n=86 paired questions). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `recall_at_k` | 71 | -0.113 | [-0.197, -0.028] | 0.0040 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `answer_acc` | 71 | -0.141 | [-0.225, -0.070] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `citation_acc` | 71 | -0.099 | [-0.169, -0.042] | 0.0010 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `faithfulness` | 71 | -0.167 | [-0.239, -0.108] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `abstain_acc` | 15 | +0.200 | [+0.000, +0.400] | 0.0740 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `hallucination` | 15 | -0.200 | [-0.400, +0.000] | 0.0770 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + heuristic) | `overall_pass` | 86 | -0.081 | [-0.163, +0.000] | 0.0670 | no | Not significant (95% CI includes 0 over n=86 paired questions). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `recall_at_k` | 71 | -0.169 | [-0.268, -0.085] | 0.0010 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `answer_acc` | 71 | -0.169 | [-0.268, -0.070] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `citation_acc` | 71 | -0.127 | [-0.211, -0.042] | 0.0030 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `faithfulness` | 71 | -0.223 | [-0.304, -0.150] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `abstain_acc` | 15 | +0.200 | [+0.000, +0.400] | 0.0690 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `hallucination` | 15 | -0.200 | [-0.400, +0.000] | 0.0620 | no | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| Offline Extractive RAG (+ reranker (final)) | LLM RAG (MiniLM + CrossEncoder) | `overall_pass` | 86 | -0.105 | [-0.198, -0.012] | 0.0340 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `recall_at_k` | 71 | -0.113 | [-0.197, -0.042] | 0.0100 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `answer_acc` | 71 | -0.085 | [-0.155, -0.028] | 0.0040 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `citation_acc` | 71 | -0.099 | [-0.169, -0.042] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `faithfulness` | 71 | -0.074 | [-0.131, -0.022] | 0.0010 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `abstain_acc` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `hallucination` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + heuristic) | `overall_pass` | 86 | -0.070 | [-0.128, -0.023] | 0.0010 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `recall_at_k` | 71 | -0.169 | [-0.268, -0.070] | 0.0010 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `answer_acc` | 71 | -0.113 | [-0.197, -0.028] | 0.0120 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `citation_acc` | 71 | -0.127 | [-0.211, -0.042] | 0.0040 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `faithfulness` | 71 | -0.131 | [-0.215, -0.059] | 0.0005 | YES (p<0.05) | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `abstain_acc` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `hallucination` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (Hybrid + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `overall_pass` | 86 | -0.093 | [-0.163, -0.023] | 0.0070 | YES (p<0.05) | Significant at 95% CI (n=86 paired questions; CI excludes 0). |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `recall_at_k` | 71 | -0.056 | [-0.127, +0.000] | 0.1180 | no | Not significant (95% CI includes 0 over n=71 paired questions). |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `answer_acc` | 71 | -0.028 | [-0.085, +0.028] | 0.4740 | no | Not significant (95% CI includes 0 over n=71 paired questions). |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `citation_acc` | 71 | -0.028 | [-0.085, +0.028] | 0.4630 | no | Not significant (95% CI includes 0 over n=71 paired questions). |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `faithfulness` | 71 | -0.056 | [-0.117, +0.002] | 0.0560 | no | Not significant (95% CI includes 0 over n=71 paired questions). |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `abstain_acc` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `hallucination` | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | no | Identical scores across all n=15 paired questions; not significant. |
| LLM RAG (MiniLM + heuristic) | LLM RAG (MiniLM + CrossEncoder) | `overall_pass` | 86 | -0.023 | [-0.070, +0.023] | 0.4410 | no | Not significant (95% CI includes 0 over n=86 paired questions). |

## LLM Error Analysis (11 cases)

- **Counts by cause:** `{'bad retrieval': 0, 'model ignored context': 4, 'wrong refusal': 7, 'answered out of scope': 0, 'rate limit / api error': 0}`

### model ignored context (4)
- **Q:** According to SRMIST Ordinance for Examinations (page 21), what is specified about students have brought hall ticket have? | **Expected:** `examination-policy.md p.21` | **Answer:** According to the SRMIST Ordinance for Examinations, students who have not brought their hall ticket have to approach the Chief Superintendent to obtain a duplic
- **Q:** According to SRMIST Ordinance for Examinations (page 38), what is specified about lavender blue facings lavender blue facings? | **Expected:** `examination-policy.md p.38` | **Answer:** According to the SRMIST Ordinance for Examinations, the colors specified with lavender and blue facings are:

* **UG:** Lavender with blue facings [1]
* **PG:**
- **Q:** According to SRMIST Ordinance for Examinations (page 40), what is specified about mention regard particular subject reason rejection? | **Expected:** `examination-policy.md p.40` | **Answer:** According to the SRMIST Ordinance for Examinations, the checklist specifies: "Any standard data book required. If yes, mention then with regard to particular su
- **Q:** In SRMIST MCA Academic Regulations 2020 (page 22), what is the official rule or procedure regarding talks field visits self study nptel? | **Expected:** `mca_pg_regulations.md p.22` | **Answer:** According to the SRMIST MCA Academic Regulations 2020, CLA-4 is generally a combination from among one or more options, which include Tech. Talks, Field Visits,

### wrong refusal (7)
- **Q:** In SRMIST MCA Academic Regulations 2020 (page 1), what exact number, percentage, or duration applies to academic regulations master computer applications years? | **Expected:** `mca_pg_regulations.md p.1` | **Answer:** I don't know.
- **Q:** According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please, and in SRMIST Ordinance for Examinations (page 5), what is the official rule or procedure regarding provided condition maximum period prescribed passing? | **Expected:** `academic-calendar-2025-2026-fsh.md p.2` | **Answer:** I don't know. The public documents do not cover this.
- **Q:** In SRMIST Ordinance for Examinations (page 2), what exact number, percentage, or duration applies to student appear courses during semester examinations, and in SRMIST Ordinance for Examinations (page 7), what is the official rule or procedure regarding candidate fails present himself herself examination? | **Expected:** `examination-policy.md p.2` | **Answer:** I don't know.
- **Q:** In SRMIST Ordinance for Examinations (page 8), what is the official rule or procedure regarding refund examination allowed candidate name withdrawn, and in SRMIST Ordinance for Examinations (page 13), what exact number, percentage, or duration applies to complaints against question papers complaints against? | **Expected:** `examination-policy.md p.8` | **Answer:** I don't know. The public documents do not cover this.
- **Q:** According to SRMIST Ordinance for Examinations (page 10), what is specified about wherever there passing minimum internal assessment, and in SRMIST Ordinance for Examinations (page 15), what exact number, percentage, or duration applies to supplementary examinations conducted within months date? | **Expected:** `examination-policy.md p.10` | **Answer:** I don't know. The public documents do not cover this.
- **Q:** In SRMIST Ordinance for Examinations (page 12), what is the official rule or procedure regarding purpose relation mean wife husband sister, and in SRMIST Ordinance for Examinations (page 17), what exact number, percentage, or duration applies to duties hall superintendent report duty well? | **Expected:** `examination-policy.md p.12` | **Answer:** I don't know. The public documents do not cover this.
- **Q:** In SRMIST Ordinance for Examinations (page 16), what is the official rule or procedure regarding case student lost hall ticket student, and according to SRMIST Ordinance for Examinations (page 21), what is specified about students have brought hall ticket have? | **Expected:** `examination-policy.md p.16` | **Answer:** I don't know. The public documents do not cover this.

