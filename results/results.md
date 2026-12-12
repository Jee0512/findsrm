# FindSRM Evaluation Results

_Last updated: 2026-12-12 07:55:13 UTC | Golden set: `data/golden.jsonl` (86 questions: 71 answerable incl. 10 multi-fact, 15 unanswerable) | include_samples=False_

| experiment | recall_at_k | mrr | answer_acc | citation_acc | faithfulness | abstain_acc | hallucination | ms_per_q | tokens | cost_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline: fixed + bm25 | 0.68 | 0.64 | 0.10 | 0.08 | 0.14 | 0.87 | 0.13 | 11.3 | 0 | $0.0000 |
| + paragraph chunking | 0.93 | 0.88 | 0.87 | 0.87 | 0.93 | 0.80 | 0.20 | 29.2 | 0 | $0.0000 |
| + dense only | 0.96 | 0.89 | 0.86 | 0.86 | 0.90 | 0.80 | 0.20 | 30.6 | 0 | $0.0000 |
| + hybrid (RRF) | 0.96 | 0.90 | 0.87 | 0.89 | 0.90 | 0.80 | 0.20 | 28.4 | 0 | $0.0000 |
| + reranker (final) | 0.96 | 0.92 | 0.90 | 0.90 | 0.93 | 0.80 | 0.20 | 35.6 | 0 | $0.0000 |

## Metrics with 95% Bootstrap Confidence Intervals

| experiment | recall_at_k (95% CI) | mrr (95% CI) | answer_acc (95% CI) | citation_acc (95% CI) | abstain_acc (95% CI) | hallucination (95% CI) |
|---|---|---|---|---|---|---|
| baseline: fixed + bm25 | 0.68 [0.56, 0.79] | 0.64 [0.54, 0.75] | 0.10 [0.04, 0.17] | 0.08 [0.03, 0.15] | 0.87 [0.67, 1.00] | 0.13 [0.00, 0.33] |
| + paragraph chunking | 0.93 [0.86, 0.99] | 0.88 [0.82, 0.94] | 0.87 [0.80, 0.94] | 0.87 [0.79, 0.94] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] |
| + dense only | 0.96 [0.90, 1.00] | 0.89 [0.83, 0.94] | 0.86 [0.77, 0.94] | 0.86 [0.77, 0.93] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] |
| + hybrid (RRF) | 0.96 [0.90, 1.00] | 0.90 [0.85, 0.96] | 0.87 [0.80, 0.94] | 0.89 [0.82, 0.96] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] |
| + reranker (final) | 0.96 [0.90, 1.00] | 0.92 [0.88, 0.97] | 0.90 [0.83, 0.97] | 0.90 [0.83, 0.96] | 0.80 [0.60, 1.00] | 0.20 [0.00, 0.40] |

## Paired Bootstrap Significance Tests

_Statistical Power Note: Answerable metrics are paired over `n=71` questions and abstention/hallucination metrics over `n=15` unanswerable questions. Differences smaller than ~8–10% on `n=71` or ~25% on `n=15` commonly have 95% paired CIs overlapping zero and are honestly reported as NOT statistically significant._

| Comparison | Metric | n | Delta (B - A) | 95% Paired CI | p-value | Significant? | Note |
|---|---|---:|---:|---|---:|---|---|
| baseline: fixed + bm25 -> + paragraph chunking | answer_acc | 71 | +0.775 | [+0.676, +0.873] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| baseline: fixed + bm25 -> + paragraph chunking | recall_at_k | 71 | +0.254 | [+0.155, +0.352] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| baseline: fixed + bm25 -> + paragraph chunking | citation_acc | 71 | +0.789 | [+0.690, +0.887] | 0.0005 | **Yes** | Significant at 95% CI (n=71 paired questions; CI excludes 0). |
| baseline: fixed + bm25 -> + paragraph chunking | abstain_acc | 15 | -0.067 | [-0.200, +0.000] | 0.7090 | No | Not significant (95% CI includes 0; small sample n=15 has limited statistical power). |
| + paragraph chunking -> + dense only | answer_acc | 71 | -0.014 | [-0.070, +0.028] | 0.7880 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + paragraph chunking -> + dense only | recall_at_k | 71 | +0.028 | [-0.028, +0.085] | 0.4500 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + paragraph chunking -> + dense only | citation_acc | 71 | -0.014 | [-0.070, +0.028] | 0.7760 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + paragraph chunking -> + dense only | abstain_acc | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | No | Identical scores across all n=15 paired questions; not significant. |
| + dense only -> + hybrid (RRF) | answer_acc | 71 | +0.014 | [-0.028, +0.070] | 0.7740 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + dense only -> + hybrid (RRF) | recall_at_k | 71 | +0.000 | [-0.042, +0.042] | 1.0000 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + dense only -> + hybrid (RRF) | citation_acc | 71 | +0.028 | [+0.000, +0.070] | 0.2760 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + dense only -> + hybrid (RRF) | abstain_acc | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | No | Identical scores across all n=15 paired questions; not significant. |
| + hybrid (RRF) -> + reranker (final) | answer_acc | 71 | +0.028 | [+0.000, +0.070] | 0.2560 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + hybrid (RRF) -> + reranker (final) | recall_at_k | 71 | +0.000 | [-0.056, +0.056] | 1.0000 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + hybrid (RRF) -> + reranker (final) | citation_acc | 71 | +0.014 | [+0.000, +0.042] | 0.7540 | No | Not significant (95% CI includes 0 over n=71 paired questions). |
| + hybrid (RRF) -> + reranker (final) | abstain_acc | 15 | +0.000 | [+0.000, +0.000] | 1.0000 | No | Identical scores across all n=15 paired questions; not significant. |

## Failure Report (+ reranker (final)) — 10 failed
1. **[numeric]** In SRMIST MCA Academic Regulations 2020 (page 1), what exact number, percentage, or duration applies to academic regulations master computer applications years?
   - **Reason:** Retrieval miss (expected evidence not in top-3)
   - **Retrieved:** `mca_pg_regulations.md#7, mca_pg_regulations.md#2, mca_pg_regulations.md#8` — SRMIST MCA Academic Regulations 2020: R.1.0 Admission R.1.1 Number of Seats: The number of seats in Master of Computer Applications (M.C.A) ...
   - **Answer:** R.2.0 Structure of the Master of Computer Applications (M.C.A) Programme R.2.1 Applicability of this Regulation: These regulations are applicable to M.C.A Programme offered from the Academic Year 2020 – 21. [1]
2. **[multi-fact]** According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please, and in SRMIST Ordinance for Examinations (page 5), what is the official rule or procedure regarding provided condition maximum period prescribed passing?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `academic-calendar-2025-2026-fsh.md#1, examination-policy.md#4, academic-calendar-2025-2026-fsh.md#0` — SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities): Note: · Please don’t modify the columns. If some parameters are not ap...
   - **Answer:** I don't know. The public documents do not cover this.
3. **[multi-fact]** In SRMIST Ordinance for Examinations (page 2), what exact number, percentage, or duration applies to student appear courses during semester examinations, and in SRMIST Ordinance for Examinations (page 7), what is the official rule or procedure regarding candidate fails present himself herself examination?
   - **Reason:** Retrieval miss (expected evidence not in top-3)
   - **Retrieved:** `examination-policy.md#25, examination-policy.md#5, examination-policy.md#1` — SRMIST Ordinance for Examinations: 4. The Committee shall consider the report of the person detecting the unfair means during the examinatio...
   - **Answer:** If a student did not appear for all the courses during the end semester examinations (University examinations) of the previous semester, he or she shall give an appeal to the Vice-Chancellor through concerned head of the institution within two weeks from the commencement of University examinations with valid reasons (medical grounds). [1]
4. **[multi-fact]** In SRMIST Ordinance for Examinations (page 8), what is the official rule or procedure regarding refund examination allowed candidate name withdrawn, and in SRMIST Ordinance for Examinations (page 13), what exact number, percentage, or duration applies to complaints against question papers complaints against?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `examination-policy.md#18, examination-policy.md#7, examination-policy.md#12` — SRMIST Ordinance for Examinations: Also shade appropriate box in the OMR attendance sheet. Fill up other details in the OMR attendance sheet...
   - **Answer:** I don't know. The public documents do not cover this.
5. **[multi-fact]** According to SRMIST Ordinance for Examinations (page 10), what is specified about wherever there passing minimum internal assessment, and in SRMIST Ordinance for Examinations (page 15), what exact number, percentage, or duration applies to supplementary examinations conducted within months date?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `examination-policy.md#9, examination-policy.md#27, examination-policy.md#32` — SRMIST Ordinance for Examinations: 5. The OMR sheets for the Practical External Examinations are also printed and sent to the faculty concer...
   - **Answer:** I don't know. The public documents do not cover this.
6. **[multi-fact]** In SRMIST Ordinance for Examinations (page 12), what is the official rule or procedure regarding purpose relation mean wife husband sister, and in SRMIST Ordinance for Examinations (page 17), what exact number, percentage, or duration applies to duties hall superintendent report duty well?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `examination-policy.md#11, examination-policy.md#16, examination-policy.md#18` — SRMIST Ordinance for Examinations: 8. No person shall be appointed as Paper-Setter / Examiner (a) If he/she has written or revised a help-bo...
   - **Answer:** I don't know. The public documents do not cover this.
7. **[multi-fact]** In SRMIST Ordinance for Examinations (page 16), what is the official rule or procedure regarding case student lost hall ticket student, and according to SRMIST Ordinance for Examinations (page 21), what is specified about students have brought hall ticket have?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `examination-policy.md#20, examination-policy.md#15, examination-policy.md#21` — SRMIST Ordinance for Examinations: is not displayed, he or she can contact the chief superintendent immediately. 3. If any of the students w...
   - **Answer:** I don't know. The public documents do not cover this.
8. **[unanswerable]** What is the hostel curfew in-time for first year students?
   - **Reason:** Hallucination (failed to abstain on unanswerable question)
   - **Retrieved:** `mca_pg_regulations.md#13, examination-policy.md#33, mca_pg_regulations.md#30` — SRMIST MCA Academic Regulations 2020: b. Has any ‘Pending Disciplinary Actions’ against him/her from the previous semesters During the Break...
   - **Answer:** b) The student has successfully completed the course requirements and has passed all the prescribed examinations in all the four semesters within a maximum period of FOUR years reckoned from the commencement of the first semester to which candidate was admitted. [1]
9. **[unanswerable]** Who is the current Vice Chancellor of SRMIST by name?
   - **Reason:** Hallucination (failed to abstain on unanswerable question)
   - **Retrieved:** `examination-policy.md#50, examination-policy.md#5, examination-policy.md#42` — SRMIST Ordinance for Examinations: ANNEXURE: IV ONLINE ASSESSMENTS FOR THE COURSES OFFERED THROUGH ONLINE 1. The Evaluation shall include tw...
   - **Answer:** Arrival of the Chancellor, SRMIST: The Vice-Chancellor, Pro-Vice Chancellors and the Registrar will receive the Chancellor on his arrival. [1]
10. **[unanswerable]** How do I apply for a student visa to study abroad?
   - **Reason:** Hallucination (failed to abstain on unanswerable question)
   - **Retrieved:** `mca_pg_regulations.md#14, mca_pg_regulations.md#15, mca_pg_regulations.md#13` — SRMIST MCA Academic Regulations 2020: EIGHT semesters. This mentioned time duration is counted excluding semesters withdrawn on medical grou...
   - **Answer:** R.5.0 Temporary Break of Study from a Programme R.5.1 Temporary Break: A student may be permitted by the Head of the Institution to withdraw from the programme for a semester or longer for reasons of ill health or other valid reasons. [1] He/she shall apply to the Head of the Institution in advance but not later than the last date of registering for the end semester examinations of the year in question. [1]
