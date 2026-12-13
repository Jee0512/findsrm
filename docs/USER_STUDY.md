# FindSRM Classmate Usability Study Protocol (`NOT YET RUN`)

> **Status:** **NOT YET RUN** — waiting for volunteer classmate sessions (`target n = 5–10` MCA/CS students). No participant responses have been collected or fabricated yet.

---

## 1. Informed Consent Note (Read Before Starting)

You are invited to try **FindSRM**, an unofficial student-built RAG prototype for querying public SRMIST academic regulations, calendars, and examination rules.

- **Voluntary participation:** Participation is completely voluntary; you may stop at any time without penalty.
- **No personal data collected:** Do **not** enter your name, register number, email, phone number, or personal grades. Responses are recorded strictly by anonymous participant ID (`P1`, `P2`, …).
- **Disclaimer:** FindSRM is an **unofficial student project**, not affiliated with SRMIST. Always verify critical academic or examination rules with the official SRMIST office.

---

## 2. Usability Task List (Moderator Script, 10–15 min per participant)

Start FindSRM locally:
```powershell
C:\Users\jeeva\AppData\Local\Python\pythoncore-3.14-64\python.exe -m uvicorn app.api:app --reload --port 8001
```

Ask each participant to complete these 5 tasks unassisted while thinking aloud (record pass/fail and time per task):

1. **Task 1 (Batch Clarification & Citation Check):** Find the minimum attendance percentage required to sit for the end-semester examination for a `2020 admission` MCA student, then open the highlighted **Cited evidence** card to verify the page number.
2. **Task 2 (Follow-Up Memory):** Without retyping the whole question, ask a short follow-up about the maximum medical condonation percentage (`"What about condonation percentage?"`).
3. **Task 3 (Structured Academic Calendar Lookup):** Filter or ask when Semester 3 classes commence for II Year PG students in FSH 2025–2026 and check the structured calendar schedule table.
4. **Task 4 (Abstention / Out-of-Scope Safety Check):** Ask an unindexed hostel or bank loan question (e.g., `"What is the hostel curfew time?"`), observe whether the app abstains cleanly, and check which official office and suggested questions are shown.
5. **Task 5 (Conflict / Transparency Exploration):** Switch to the **Evaluation** tab and locate (a) which baseline has the lowest hallucination rate and (b) one metric marked `NOT YET VALIDATED against human scores`.

---

## 3. System Usability Scale (SUS) Questionnaire (Brooke, 1996)

Rate each statement from **1 (Strongly Disagree)** to **5 (Strongly Agree)** after completing all 5 tasks:

1. I think that I would like to use FindSRM frequently. (`sus_1`)
2. I found FindSRM unnecessarily complex. (`sus_2`)
3. I thought FindSRM was easy to use. (`sus_3`)
4. I think that I would need the support of a technical person to be able to use FindSRM. (`sus_4`)
5. I found the various functions in FindSRM were well integrated. (`sus_5`)
6. I thought there was too much inconsistency in FindSRM. (`sus_6`)
7. I would imagine that most students would learn to use FindSRM very quickly. (`sus_7`)
8. I found FindSRM very cumbersome to use. (`sus_8`)
9. I felt very confident using FindSRM. (`sus_9`)
10. I needed to learn a lot of things before I could get going with FindSRM. (`sus_10`)

---

## 4. Data Recording CSV Format & Summary Command

Save collected responses into `data/user_study_responses.csv` with this exact header:

```csv
participant_id,tasks_completed,tasks_total,avg_task_sec,sus_1,sus_2,sus_3,sus_4,sus_5,sus_6,sus_7,sus_8,sus_9,sus_10,notes
```

Then run the summary script (`95%` bootstrap CI + SUS `0–100` score + median task time):

```powershell
C:\Users\jeeva\AppData\Local\Python\pythoncore-3.14-64\python.exe scripts/summarize_user_study.py --csv data/user_study_responses.csv --out results/user_study_summary.json
```
