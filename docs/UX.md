# FindSRM UX Design, Wireframes & Usability Evaluation

---

## 1. Target Personas

### Persona 1: Aarav — First-Year / Final-Year MCA Student (Mobile-First)
- **Context:** Checks rules on his phone while commuting or outside the department office (e.g., medical condonation limits, internship weeks, Semester 3 reopening date).
- **Pain points:** 40+ page university PDFs do not reflow cleanly on mobile screens, and generic chatbots fabricate rules without distinguishing between 2020 and 2024 regulations.
- **Needs:** Short highlighted answers (`75%`, `10%`, `23/06/2025`), clickable batch selector (`2020`, `2024`, `2025`), fast follow-ups (`"What about condonation percentage?"`), and clear abstention telling him which official office to contact when a policy circular is missing.

### Persona 2: Divya — Class Representative / Exam Coordinator (Desktop User)
- **Context:** Prepares consolidated exam/revaluation reminders for classmates and cross-checks deadlines or malpractice ordinances on her laptop.
- **Pain points:** Needs exact verifiable page citations (`examination-policy.md p.29`), wants to inspect conflicting clauses (`10 marks` vs `10%` third-examiner rules), and wants auditability of benchmark accuracy before trusting any automated answer.
- **Needs:** Side-by-side cited passages with highlighted evidence spans, conflict comparison cards, structured calendar tables, and the **Evaluation** dashboard showing confidence intervals and explicit `NOT YET VALIDATED` caveats.

---

## 2. Core User Flows

1. **Batch-Aware Grounded Q&A Flow:** Landing example or typed question -> Batch gate detects admission-year dependency -> Student picks `2020 admission` -> `/ask/stream` displays animated skeleton loader + `Stop` button -> Streams answer with highlighted facts & `[1]` badges -> Student expands **Cited evidence** with exact source PDF link and page number.
2. **Follow-Up Memory Flow:** Follow-up query (e.g., `"What about condonation percentage?"`) inherits active topic/batch and resolves context from `chatHistory` (last 4 turns) -> Clear context pill confirms expansion -> **New chat** clears memory cleanly.
3. **Helpful No-Answer Routing Flow:** Unindexed question (e.g., `"Which banks provide education loans inside the campus?"`) -> Abstention gate refuses cleanly -> Displays `.no-answer-help` card with **Official office to contact**, clickable **Nearest indexed topics**, and clickable **Try a related covered question**.
4. **Transparency & Evaluation Flow:** Student switches tabs via click or keyboard (`ArrowLeft`/`ArrowRight`) -> Inspects **Headline Comparison**, **Live LLM & Judge Report** (`NOT YET VALIDATED against human scores`), **Statistical Significance**, **Document Gap Dashboard**, and **Feedback Review**.

---

## 3. Low-Fidelity Wireframes

### Desktop (`1280x800`)
```text
+-------------------------------------------------------------------------+
| [Logo] FindSRM [Unofficial]    [Chat | Evaluation | System design] [D]  |
| Topics: [All] [Academics] [Exams]           Your batch: [2020 v]        |
+-------------------------------------------------------------------------+
|                                       +-------------------------------+ |
|                                       | Minimum attendance for 2020?  | |
|                                       +-------------------------------+ |
| +---------------------------------------------------------------------+ |
| | • Minimum attendance: [75%] [1]  • Condonation cap: [10%] [1]       | |
| | [Source: MCA Regulations 2020 p.18]  [Confidence: High] [1030 ms]    | |
| | [Cited Evidence]: "...==at least 75% in all courses==..." [PDF ->]  | |
| | [Helpful] [Not helpful]   Follow up: [Summer internship?] [CLA?]    | |
| +---------------------------------------------------------------------+ |
| [ Ask about attendance, internships...               ] [Stop] [ Ask -> ]|
|        Unofficial student project · Privacy Notice                      |
+-------------------------------------------------------------------------+
```

### Phone (`390x844`)
```text
+---------------------------------------+
| [Q] FindSRM [Unofficial] [New] [Moon] |
| [   Chat  |  Evaluation  |  Design  ] |
| Topics: [All] [Academics] [Exams]     |
| Your batch: [2020 admission v]        |
+---------------------------------------+
| +-----------------------------------+ |
| | • Minimum attendance: [75%] [1]   | |
| | [Confidence: High] [Last updated] | |
| | CITED EVIDENCE                    | |
| | [1] MCA Regs 2020 (p.18) [PDF]    | |
| | ==R.8.3 Minimum Attendance: ...== | |
| +-----------------------------------+ |
| [ Ask about attendance... ] [ Ask -> ]|
|   Unofficial student project          |
+---------------------------------------+
```

---

## 4. Usability Test Protocol & SUS Questionnaire

- **Status:** **NOT YET RUN** — full moderator script, consent notice, 5 tasks, and 10-item System Usability Scale (`SUS`) questionnaire are published in [`docs/USER_STUDY.md`](USER_STUDY.md), scored via `scripts/summarize_user_study.py`.
- **Target Metrics (once collected):** SUS score (`0–100` with 95% bootstrap CI), task completion rate across 5 tasks, and median task completion time (`sec`).

---

## 5. Before / After UX Iteration Log & Real Screenshots

| Iteration | Issue Found Before | Change Applied After | Visual Verification |
|---|---|---|---|
| **1. Initial SPA vs Stage 7 UX** | Fixed dot spinner gave no layout preview; no way to abort slow/streaming replies; plain text numbers didn't pop; raw regex missed `75%` highlighting due to trailing `\b` after `%`; `**bold**` Markdown showed literal asterisks. | Added Tailwind `animate-pulse` skeleton loader, SSE `/ask/stream` with `Stop` button (`#stop-btn` + `Escape` key), `.answer-highlight` styling fixed for `%`/dates/durations, `**bold**` -> `<strong>` rendering, follow-up suggestions, and helpful no-answer office routing. | [`desktop_chat.png`](screenshots/desktop_chat.png), [`phone_chat.png`](screenshots/phone_chat.png) |
| **2. Evaluation Badge Honesty** | Headline Comparison rendered a green `REAL (measured)` pill on the Judge row, hiding `Agreement NOT YET VALIDATED against human scores`. | Updated `app.js` status rendering so any `NOT YET VALIDATED` judge status shows a clear amber warning badge matching `results/llm_eval.md`. | [`desktop_eval.png`](screenshots/desktop_eval.png), [`phone_eval.png`](screenshots/phone_eval.png) |
| **3. Accessibility & Mobile Fit** | Needed skip navigation, keyboard arrow navigation on tabs, accessible contrast on helper text, and verified zero overflow at `390px` phone width. | Added `"Skip to main content"` link, `ArrowLeft`/`ArrowRight`/`Home`/`End` tab navigation, Privacy Notice toggle, and verified **100 / 100 Lighthouse Accessibility** (`CLS = 0`) + zero console errors / zero mobile overflow in Chrome headless audit. | [`desktop_design.png`](screenshots/desktop_design.png), [`phone_design.png`](screenshots/phone_design.png) |

### Desktop & Mobile Real App Captures

| Desktop Chat (`1280x800`) | Desktop Evaluation (`1280x800`) |
|---|---|
| ![Desktop Chat](screenshots/desktop_chat.png) | ![Desktop Evaluation](screenshots/desktop_eval.png) |

| Desktop Conflict Card (`1280x800`) | Desktop System Design (`1280x800`) |
|---|---|
| ![Desktop Conflict](screenshots/desktop_conflict.png) | ![Desktop Design](screenshots/desktop_design.png) |

| Mobile Chat (`390x844`) | Mobile Evaluation (`390x844`) | Mobile Design (`390x844`) |
|---|---|---|
| ![Mobile Chat](screenshots/phone_chat.png) | ![Mobile Evaluation](screenshots/phone_eval.png) | ![Mobile Design](screenshots/phone_design.png) |
