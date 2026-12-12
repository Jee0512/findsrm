# FindSRM Live LLM Evaluation Report

_Generated: 2026-12-12 14:43:01 UTC_

**LLM run note:** provider=`gemini`, model=`gemini-3.5-flash-lite`, date=`2026-12-12 14:43:01 UTC`, settings=`temperature=0.0, min_interval_s=4.5, max_retries=3`, calls_used=`241`, total_tokens=`207,811`, cost=`$0.000000`.

- **Judge Validation Status:** **NOT YET VALIDATED** — Judge agreement is NOT YET VALIDATED until human hand scores are returned in data/hand_scores_template.csv.
- **Rate Limits Hit:** None

## Headline Comparison (95% Bootstrap CIs)

| System | Status | Recall@k (95% CI) | Answer Acc (95% CI) | Citation Acc (95% CI) | Faithfulness | Abstain Acc (95% CI) | Hallucination (95% CI) | ms/q | Tokens | Cost |
|---|---|---|---|---|---|---|---|---|---|---:|
| No-RAG LLM Baseline (no documents) | REAL (measured) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 | 0.93 [0.80, 1.00] | 0.07 [0.00, 0.20] | 5057.1 | 6,989 | $0.0000 |
| Offline Extractive RAG (+ reranker (final)) | REAL (measured) | 0.96 [0.90, 1.00] | 0.90 [0.83, 0.97] | 0.90 [0.83, 0.96] | 0.93 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 35.6 | 0 | $0.0000 |
| Best Offline Neural RAG (TF-IDF+SVD + CrossEncoder) | REAL (measured) | 0.89 [0.80, 0.96] | 0.83 [0.75, 0.92] | 0.83 [0.75, 0.92] | 0.89 | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] | 1128.1 | 0 | $0.0000 |
| LLM RAG (Hybrid + heuristic) | REAL (measured) | 0.96 [0.90, 1.00] | 0.85 [0.76, 0.93] | 0.90 [0.83, 0.96] | 0.84 | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 4322.6 | 87,021 | $0.0000 |
| LLM RAG (MiniLM + heuristic) | **NOT YET RUN** | — | — | — | — | — | — | — | — | — |
| LLM RAG (MiniLM + CrossEncoder) | **NOT YET RUN** | — | — | — | — | — | — | — | — | — |

## LLM-as-Judge (1–5 Rubric)

- **Faithfulness (1–5):** 4.67 [4.44, 4.91]
- **Relevance (1–5):** 4.66 [4.42, 4.86]
- **Human Agreement:** **NOT YET VALIDATED** (fill `data/hand_scores_template.csv`)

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

