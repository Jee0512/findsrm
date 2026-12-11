# FindSRM Evaluation Results

_Last updated: 2026-12-11 06:27:29 UTC | Golden set: 65 questions (50 answerable incl. 10 multi-fact, 15 unanswerable)_

| experiment | recall_at_k | mrr | answer_acc | citation_acc | faithfulness | abstain_acc | hallucination | ms_per_q |
|---|---|---|---|---|---|---|---|---|
| default config | 0.98 | 0.96 | 0.92 | 0.94 | 0.96 | 1.00 | 0.00 | 3.4 |

## Failure Report (default config) — 4 failed
1. **[single-fact]** Until when can a student withdraw from an elective course?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `academic_calendar_leave.md#2, examinations.md#2, attendance.md#0` — Academic Calendar, Leave & Credit Transfer: Course withdrawal from registered elective courses is permitted only within the first 2 weeks af...
   - **Answer:** I don't know. The public documents do not cover this.
2. **[single-fact]** What is the penalty for using a mobile phone in the exam hall?
   - **Reason:** False abstention (abstained on answerable question)
   - **Retrieved:** `examinations.md#4, examinations.md#1, project_internship.md#2` — Examination & Revaluation Regulations: Use of mobile phones, smart watches, or any unauthorized electronic device inside the examination hal...
   - **Answer:** I don't know. The public documents do not cover this.
3. **[single-fact]** What are the three offer categories in SRMIST campus placements?
   - **Reason:** Missing fact(s) in answer: dream, super dream
   - **Retrieved:** `placements.md#3, placements.md#1, placements.md#0` — SRMIST Career Centre & Campus Placements: Students opting for higher studies or entrepreneurship instead of campus placements submit an opt-...
   - **Answer:** Campus recruitment and pre-placement training at SRMIST are coordinated centrally by the Directorate of Career Centre across Kattankulathur and sister campuses. Pre-placement offers converted from summer internships count toward a student's placement record according to Career Centre rules.
4. **[multi-fact]** What is the weightage of continuous reviews versus the final viva for the project, and how long is the mandatory internship?
   - **Reason:** Retrieval miss (expected evidence not in top-3)
   - **Retrieved:** `project_internship.md#4, project_internship.md#1, project_internship.md#2` — Final Year Project & Mandatory Internship: The final project viva voce is conducted jointly by one internal examiner and one external examin...
   - **Answer:** Total project marks are weighted at 40 percent for continuous internal reviews and 60 percent for the final viva voce and thesis report. The final project viva voce is conducted jointly by one internal examiner and one external examiner.
