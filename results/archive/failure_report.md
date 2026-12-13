# FindSRM Error Analysis & Failure Report

_Generated: 2026-12-12 06:12:38 UTC | Golden: `data/golden.jsonl` | Total failures: 10_

## Failure Counts by Category

| Failure Category | Count |
|---|---|
| retrieval miss | 0 |
| ranking | 3 |
| wrong abstain | 4 |
| generation | 0 |
| missed abstain | 3 |

## Detailed Failures (showing 10 of 10)

### 1. [ranking] In SRMIST MCA Academic Regulations 2020 (page 1), what exact number, percentage, or duration applies to academic regulations master computer applications years?
- **Type / Detail:** `numeric` — Expected evidence found in top-10 pool but ranked outside top-3
- **Expected Evidence:** ACADEMIC REGULATIONS-2020 MASTER OF COMPUTER APPLICATIONS (M.C.A) Two Years (Full-Time) Learning Outcomes based Curriculum Framework (LOCF) FACULTY OF SCIENCE AND HUMANITIES SRM INSTITUTE OF SCIENCE AND TECHNOLOGY (Deemed to be University u/s 3 of UGC Act, 1956) Kattankulathur, Chengalpattu District 603203, Tamil Nadu, India (`mca_pg_regulations.md` p.1)
- **Retrieved Chunks:** `mca_pg_regulations.md#7` (p.8), `mca_pg_regulations.md#2` (p.3), `mca_pg_regulations.md#8` (p.9)
- **Top Chunk Preview:** SRMIST MCA Academic Regulations 2020: R.1.0 Admission R.1.1 Number of Seats: The number of seats in Master of Computer Applications (M.C.A) ...
- **Predicted Answer:** R.2.0 Structure of the Master of Computer Applications (M.C.A) Programme R.2.1 Applicability of this Regulation: These regulations are applicable to M.C.A Programme offered from the Academic Year 2020 – 21. [1]

### 2. [wrong abstain] According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please, and in SRMIST Ordinance for Examinations (page 5), what is the official rule or procedure regarding provided condition maximum period prescribed passing?
- **Type / Detail:** `multi-fact` — Evidence was in top-k but abstention gate triggered
- **Expected Evidence:** Note: · Please don’t modify the columns. (`academic-calendar-2025-2026-fsh.md` p.2)
- **Retrieved Chunks:** `academic-calendar-2025-2026-fsh.md#1` (p.2), `examination-policy.md#4` (p.5), `academic-calendar-2025-2026-fsh.md#0` (p.1)
- **Top Chunk Preview:** SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities): Note: · Please don’t modify the columns. If some parameters are not ap...
- **Predicted Answer:** I don't know. The public documents do not cover this.

### 3. [ranking] In SRMIST Ordinance for Examinations (page 2), what exact number, percentage, or duration applies to student appear courses during semester examinations, and in SRMIST Ordinance for Examinations (page 7), what is the official rule or procedure regarding candidate fails present himself herself examination?
- **Type / Detail:** `multi-fact` — Expected evidence found in top-10 pool but ranked outside top-3
- **Expected Evidence:** If a student did not appear for all the courses during the end semester examinations (University examinations) of the previous semester, he or she shall give an appeal to the Vice-Chancellor through concerned head of the institution within two weeks from the commencement of University examinations with valid reasons (medical grounds). (`examination-policy.md` p.2)
- **Retrieved Chunks:** `examination-policy.md#25` (p.26), `examination-policy.md#5` (p.6), `examination-policy.md#1` (p.2)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: 4. The Committee shall consider the report of the person detecting the unfair means during the examinatio...
- **Predicted Answer:** If a student did not appear for all the courses during the end semester examinations (University examinations) of the previous semester, he or she shall give an appeal to the Vice-Chancellor through concerned head of the institution within two weeks from the commencement of University examinations with valid reasons (medical grounds). [1]

### 4. [wrong abstain] In SRMIST Ordinance for Examinations (page 8), what is the official rule or procedure regarding refund examination allowed candidate name withdrawn, and in SRMIST Ordinance for Examinations (page 13), what exact number, percentage, or duration applies to complaints against question papers complaints against?
- **Type / Detail:** `multi-fact` — Evidence was in top-k but abstention gate triggered
- **Expected Evidence:** Refund of examination fee shall not be allowed (a) When a candidate’s name is withdrawn for non-payment of ' college/Departmental dues. (`examination-policy.md` p.8)
- **Retrieved Chunks:** `examination-policy.md#18` (p.19), `examination-policy.md#7` (p.8), `examination-policy.md#12` (p.13)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: Also shade appropriate box in the OMR attendance sheet. Fill up other details in the OMR attendance sheet...
- **Predicted Answer:** I don't know. The public documents do not cover this.

### 5. [ranking] According to SRMIST Ordinance for Examinations (page 10), what is specified about wherever there passing minimum internal assessment, and in SRMIST Ordinance for Examinations (page 15), what exact number, percentage, or duration applies to supplementary examinations conducted within months date?
- **Type / Detail:** `multi-fact` — Expected evidence found in top-10 pool but ranked outside top-3
- **Expected Evidence:** Wherever there is a passing minimum in the internal assessment marks (as prescribed in the respective guidelines of the programmes), he / she should satisfy the same for appearing the examinations. (`examination-policy.md` p.10)
- **Retrieved Chunks:** `examination-policy.md#9` (p.10), `examination-policy.md#27` (p.28), `examination-policy.md#32` (p.33)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: 5. The OMR sheets for the Practical External Examinations are also printed and sent to the faculty concer...
- **Predicted Answer:** I don't know. The public documents do not cover this.

### 6. [wrong abstain] In SRMIST Ordinance for Examinations (page 12), what is the official rule or procedure regarding purpose relation mean wife husband sister, and in SRMIST Ordinance for Examinations (page 17), what exact number, percentage, or duration applies to duties hall superintendent report duty well?
- **Type / Detail:** `multi-fact` — Evidence was in top-k but abstention gate triggered
- **Expected Evidence:** For this purpose “relation" shall mean-“Wife, husband, son, daughter, sister, wife’s brother and wife’s sister, brother's son and daughter, sister’s son and daughter, first cousin, husband’s sister, brother, nephew, niece, grandson, grand-daughter, daughter-in-law and son-inlaw”. (`examination-policy.md` p.12)
- **Retrieved Chunks:** `examination-policy.md#11` (p.12), `examination-policy.md#16` (p.17), `examination-policy.md#18` (p.19)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: 8. No person shall be appointed as Paper-Setter / Examiner (a) If he/she has written or revised a help-bo...
- **Predicted Answer:** I don't know. The public documents do not cover this.

### 7. [wrong abstain] In SRMIST Ordinance for Examinations (page 16), what is the official rule or procedure regarding case student lost hall ticket student, and according to SRMIST Ordinance for Examinations (page 21), what is specified about students have brought hall ticket have?
- **Type / Detail:** `multi-fact` — Evidence was in top-k but abstention gate triggered
- **Expected Evidence:** In case, the student lost the hall ticket, the student shall approach the office of COE and the Duplicate hall ticket shall be collected after the payment of necessary fee. (`examination-policy.md` p.16)
- **Retrieved Chunks:** `examination-policy.md#20` (p.21), `examination-policy.md#15` (p.16), `examination-policy.md#21` (p.22)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: is not displayed, he or she can contact the chief superintendent immediately. 3. If any of the students w...
- **Predicted Answer:** I don't know. The public documents do not cover this.

### 8. [missed abstain] What is the hostel curfew in-time for first year students?
- **Type / Detail:** `unanswerable` — Failed to abstain on unanswerable question (hallucination)
- **Expected Evidence:** (unanswerable) (`None` p.None)
- **Retrieved Chunks:** `mca_pg_regulations.md#13` (p.14), `examination-policy.md#33` (p.34), `mca_pg_regulations.md#30` (p.31)
- **Top Chunk Preview:** SRMIST MCA Academic Regulations 2020: b. Has any ‘Pending Disciplinary Actions’ against him/her from the previous semesters During the Break...
- **Predicted Answer:** b) The student has successfully completed the course requirements and has passed all the prescribed examinations in all the four semesters within a maximum period of FOUR years reckoned from the commencement of the first semester to which candidate was admitted. [1]

### 9. [missed abstain] Who is the current Vice Chancellor of SRMIST by name?
- **Type / Detail:** `unanswerable` — Failed to abstain on unanswerable question (hallucination)
- **Expected Evidence:** (unanswerable) (`None` p.None)
- **Retrieved Chunks:** `examination-policy.md#50` (p.51), `examination-policy.md#5` (p.6), `examination-policy.md#42` (p.43)
- **Top Chunk Preview:** SRMIST Ordinance for Examinations: ANNEXURE: IV ONLINE ASSESSMENTS FOR THE COURSES OFFERED THROUGH ONLINE 1. The Evaluation shall include tw...
- **Predicted Answer:** Arrival of the Chancellor, SRMIST: The Vice-Chancellor, Pro-Vice Chancellors and the Registrar will receive the Chancellor on his arrival. [1]

### 10. [missed abstain] How do I apply for a student visa to study abroad?
- **Type / Detail:** `unanswerable` — Failed to abstain on unanswerable question (hallucination)
- **Expected Evidence:** (unanswerable) (`None` p.None)
- **Retrieved Chunks:** `mca_pg_regulations.md#14` (p.15), `mca_pg_regulations.md#15` (p.16), `mca_pg_regulations.md#13` (p.14)
- **Top Chunk Preview:** SRMIST MCA Academic Regulations 2020: EIGHT semesters. This mentioned time duration is counted excluding semesters withdrawn on medical grou...
- **Predicted Answer:** R.5.0 Temporary Break of Study from a Programme R.5.1 Temporary Break: A student may be permitted by the Head of the Institution to withdraw from the programme for a semester or longer for reasons of ill health or other valid reasons. [1] He/she shall apply to the Head of the Institution in advance but not later than the last date of registering for the end semester examinations of the year in question. [1]
