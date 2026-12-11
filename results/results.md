# FindSRM Evaluation Results

_Last updated: 2026-12-11 15:15:35 UTC | Golden set: `data/golden.jsonl` (86 questions: 71 answerable incl. 10 multi-fact, 15 unanswerable) | include_samples=False_

| experiment | recall_at_k | mrr | answer_acc | citation_acc | faithfulness | abstain_acc | hallucination | ms_per_q | tokens | cost_usd |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline: fixed + bm25 | 0.68 | 0.63 | 0.11 | 0.10 | 0.14 | 0.87 | 0.13 | 13.6 | 0 | $0.0000 |
| + paragraph chunking | 0.93 | 0.88 | 0.89 | 0.89 | 0.93 | 0.80 | 0.20 | 16.2 | 0 | $0.0000 |
| + dense only | 0.96 | 0.84 | 0.86 | 0.89 | 0.90 | 0.80 | 0.20 | 17.5 | 0 | $0.0000 |
| + hybrid (RRF) | 0.96 | 0.90 | 0.89 | 0.90 | 0.90 | 0.80 | 0.20 | 16.1 | 0 | $0.0000 |
| + reranker (final) | 0.96 | 0.92 | 0.89 | 0.90 | 0.93 | 0.80 | 0.20 | 30.0 | 0 | $0.0000 |

## Failure Report (+ reranker (final)) — 11 failed
1. **[numeric]** In SRMIST MCA Academic Regulations 2020 (page 1), what exact number, percentage, or duration applies to academic regulations master computer applications years?
   - **Reason:** Retrieval miss (expected evidence not in top-3)
   - **Retrieved:** `mca_pg_regulations.md#7, mca_pg_regulations.md#2, mca_pg_regulations.md#8` — SRMIST MCA Academic Regulations 2020: R.1.0 Admission R.1.1 Number of Seats: The number of seats in Master of Computer Applications (M.C.A) ...
   - **Answer:** R.2.0 Structure of the Master of Computer Applications (M.C.A) Programme R.2.1 Applicability of this Regulation: These regulations are applicable to M.C.A Programme offered from the Academic Year 2020 – 21. C) The Minimum Percentage of Marks / CGPA prescribed by SRMIST. R.1.0 Admission R.1.1 Number of Seats: The number of seats in Master of Computer Applications (M.C.A) programme for which admission is to be made in the Faculty of Science and Humanities will be decided by the Board of Management of SRM Institute of Science and Technology.
2. **[multi-fact]** According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please, and in SRMIST Ordinance for Examinations (page 5), what is the official rule or procedure regarding provided condition maximum period prescribed passing?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `academic-calendar-2025-2026-fsh.md#1, examination-policy.md#4, academic-calendar-2025-2026-fsh.md#0` — SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities): Note: · Please don’t modify the columns. If some parameters are not ap...
   - **Answer:** I don't know. The public documents do not cover this.
3. **[multi-fact]** In SRMIST Ordinance for Examinations (page 2), what exact number, percentage, or duration applies to student appear courses during semester examinations, and in SRMIST Ordinance for Examinations (page 7), what is the official rule or procedure regarding candidate fails present himself herself examination?
   - **Reason:** Retrieval miss (expected evidence not in top-3)
   - **Retrieved:** `examination-policy.md#25, examination-policy.md#5, examination-policy.md#1` — SRMIST Ordinance for Examinations: 4. The Committee shall consider the report of the person detecting the unfair means during the examinatio...
   - **Answer:** If a student did not appear for all the courses during the end semester examinations (University examinations) of the previous semester, he or she shall give an appeal to the Vice-Chancellor through concerned head of the institution within two weeks from the commencement of University examinations with valid reasons (medical grounds). If the Unfair Means adopted by a candidate come to the notice of the University after the Examination, his/her case will be decided by the Unfair Means Committee on such evidence as may be available after giving the candidate reasonable opportunity to defend himself/herself. This include arrear / failed courses to which the student will be appearing.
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
   - **Answer:** b) The student has successfully completed the course requirements and has passed all the prescribed examinations in all the four semesters within a maximum period of FOUR years reckoned from the commencement of the first semester to which candidate was admitted. R.3.4 Eligibility for Enrolment: A student will be eligible for enrolment only if he/she satisfies the enrolment requirement specified in R.3.0 and will be permitted to enroll only if he/she has cleared all dues to the SRMIST, Hostel, Library, NCC etc. However a student may complete the programme at a slower pace by taking more time but in any case not more than
9. **[unanswerable]** Who is the current Vice Chancellor of SRMIST by name?
   - **Reason:** Hallucination (failed to abstain on unanswerable question)
   - **Retrieved:** `examination-policy.md#50, examination-policy.md#5, examination-policy.md#42` — SRMIST Ordinance for Examinations: ANNEXURE: IV ONLINE ASSESSMENTS FOR THE COURSES OFFERED THROUGH ONLINE 1. The Evaluation shall include tw...
   - **Answer:** Arrival of the Chancellor, SRMIST: The Vice-Chancellor, Pro-Vice Chancellors and the Registrar will receive the Chancellor on his arrival. Each award of Degree at undergraduate and postgraduate levels and post graduate diploma for online mode shall be assigned a Unique Identification Number and shall have photograph and Aadhaar number or other government recognized identifier or Passport number, as applicable, with other relevant details of the learner along with the Programme name.
10. **[unanswerable]** How do I apply for a student visa to study abroad?
   - **Reason:** Hallucination (failed to abstain on unanswerable question)
   - **Retrieved:** `mca_pg_regulations.md#14, mca_pg_regulations.md#15, mca_pg_regulations.md#13` — SRMIST MCA Academic Regulations 2020: EIGHT semesters. This mentioned time duration is counted excluding semesters withdrawn on medical grou...
   - **Answer:** R.5.0 Temporary Break of Study from a Programme R.5.1 Temporary Break: A student may be permitted by the Head of the Institution to withdraw from the programme for a semester or longer for reasons of ill health or other valid reasons. He/she shall apply to the Head of the Institution in advance but not later than the last date of registering for the end semester examinations of the year in question.
11. **[multi-fact]** According to SRMIST MCA Academic Regulations 2020, what is the minimum attendance required to write the end semester exam, and what is the maximum condonation percentage allowed?
   - **Reason:** Missing fact(s) in answer: 10%
   - **Retrieved:** `mca_pg_regulations.md#17, mca_pg_regulations.md#4, mca_pg_regulations.md#23` — SRMIST MCA Academic Regulations 2020: R.8.2 Attendance Marking: Every teaching staff member handling a class will take attendance till the l...
   - **Answer:** Without the minimum attendance of 75%, students become ineligible to write the end semester examination. An attendance of 75% is considered to be the minimum required for a student to get just enough input on the course syllabus through class room contact hours to make him/ her eligible to appear in the end semester examination. However, the minimum attendance requirement of 75% allows a student the facility to use the balance 25% to account for illnesses, permitted assignments such as job interviews, inter-university sports meets, inter-collegiate/interuniversity competitions, accidents, unforeseen emergencies etc.
