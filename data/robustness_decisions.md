# Robustness Set Review Decisions Log

Decisions applied to `data/robustness_draft.jsonl` when promoting approved rows to `data/robustness.jsonl`.

## Summary
- Drop rows: none
- Fix rows: none
- Approved & promoted to `data/robustness.jsonl`: **76** rows (`rob-001`–`rob-066`, `rob-097`–`rob-106`; counts: `{'paraphrase': 22, 'typo': 22, 'short_messy': 22, 'prompt_injection': 10}`)
- Held out pending native-speaker verification (`data/robustness_pending.md`): **30** rows (`rob-067`–`rob-086` Tanglish, `rob-087`–`rob-096` Tamil)

## Reason Log

| Scope | Row IDs | Action | Reason |
|---|---|---|---|
| Paraphrases, Typos, Short Messy, Prompt Injections | `rob-001`–`rob-066`, `rob-097`–`rob-106` (76 rows) | Approved & promoted | Reviewer approved all non-Tanglish/non-Tamil rows with no drops or wording edits. |
| Tanglish | `rob-067`–`rob-086` (20 rows) | Deferred to `data/robustness_pending.md` | Needs native-speaker verification before inclusion in `data/robustness.jsonl`. |
| Tamil-script | `rob-087`–`rob-096` (10 rows) | Deferred to `data/robustness_pending.md` | Needs native-speaker verification before inclusion in `data/robustness.jsonl`. |
