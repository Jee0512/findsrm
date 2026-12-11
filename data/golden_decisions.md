# Golden Set Review Decisions Log

Decisions applied to `data/golden_draft.jsonl` from `data/golden_triage.md` (nothing promoted to `data/golden.jsonl` yet).

## Dropped / Pending Replacement

| Original Row # | Category | Doc / Page | Question | Action | Reason |
|---|---|---|---|---|---|
| #1 | single-fact | `academic-calendar-2025-2026-fsh.md` / p.2 | According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please? | Dropped | Question quality: overly vague boilerplate fragment ("Note: · Please don't modify the columns.") |
| #24 | single-fact | `examination-policy.md` / p.23 | According to SRMIST Ordinance for Examinations (page 23), what is specified about examination? | Dropped | Question quality: overly vague sentence fragment ("that are required for the examination.") |
| #67 | multi-fact | `examination-policy.md` / p.18, 23 | In SRMIST Ordinance for Examinations (page 18), what is the official rule or procedure regarding make frequent announcement examinee check themselves, and according to SRMIST Ordinance for Examinations (page 23), what is specified about examination? | Dropped | Question quality: overly vague second half + near-duplicate of row #19 (Jaccard=0.79 >= 0.75) |
| #78 | unanswerable | `-` / `-` | What is the dress code for the annual convocation ceremony? | Removed (awaiting replacement pick) | False unanswerable: `examination-policy.md` covers academic robes/hoods on pages 36–39 (flagged by BM25/Dense overlap check) |

## Other Flagged Rows in Section B (Confirmed Kept)
- `#69` (*hostel curfew in-time*), `#73` (*current Vice Chancellor by name*), `#74` (*student visa to study abroad*), `#82` (*Milan cultural fest date*): confirmed kept as unanswerable rows.

## Replacements Drafted & Confirmed
- **Replacement for dropped `#67` (`multi-fact`)**: Added `multi-fact` question on `mca_pg_regulations.md` (p.18) asking for minimum attendance (`75%`) and maximum condonation (`10%`) — confirmed.
- **Replacement for `#78` (`unanswerable`)**: Selected **Candidate 2** (*"Which route numbers do SRM shuttle buses take between Potheri railway station and campus?"*) — confirmed.
- **Section C (15 spot-check rows)**: Reviewer confirmed **none found** (0 errors in random sample).
