# Golden Set Review Decisions Log

Decisions applied to `data/golden_draft.jsonl` from `data/golden_triage.md` (nothing promoted to `data/golden.jsonl` yet).

## Dropped / Pending Replacement

| Original Row # | Category | Doc / Page | Question | Action | Reason |
|---|---|---|---|---|---|
| #1 | single-fact | `academic-calendar-2025-2026-fsh.md` / p.2 | According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please? | Dropped | Question quality: overly vague boilerplate fragment ("Note: · Please don't modify the columns.") |
| #24 | single-fact | `examination-policy.md` / p.23 | According to SRMIST Ordinance for Examinations (page 23), what is specified about examination? | Dropped | Question quality: overly vague sentence fragment ("that are required for the examination.") |
| #67 | multi-fact | `examination-policy.md` / p.18, 23 | In SRMIST Ordinance for Examinations (page 18), what is the official rule or procedure regarding make frequent announcement examinee check themselves, and according to SRMIST Ordinance for Examinations (page 23), what is specified about examination? | Dropped | Question quality: overly vague second half + near-duplicate of row #19 (Jaccard=0.79 >= 0.75) |
| #78 | unanswerable | `-` / `-` | What is the dress code for the annual convocation ceremony? | Removed (awaiting replacement pick) | False unanswerable: `examination-policy.md` covers academic robes/hoods on pages 36–39 (flagged by BM25/Dense overlap check) |

## Other Flagged Rows in Section B (Kept Pending Confirmation)
- `#69` (*hostel curfew in-time*), `#73` (*current Vice Chancellor by name*), `#74` (*student visa to study abroad*), `#82` (*Milan cultural fest date*): kept as drafted unanswerable rows because only generic words (`hostel`, `vice-chancellor`, `programme`, `examination`) overlap with current docs and the specific answers are absent.
