# FindSRM — Live Demo Scripts & 10 Panel Q&As

> Always start the app locally on port **8001**:  
> `python -m uvicorn app.api:app --reload --port 8001`  
> Open `http://127.0.0.1:8001`.

---

## Exact Demo Prompts Cheat Sheet

| Purpose | Exact Question / Action to Enter | Expected Behaviour |
|---|---|---|
| 1. Clean grounded rule + Batch selector | Set Batch `2020`, ask: `What is the minimum attendance percentage required in MCA?` | Streams highlighted `75%` rule from `mca_pg_regulations.md` with inline `[1]` badge + confidence chip (`High`). |
| 2. `"Why this answer"` inspection | Expand `Why this answer` under the answer | Shows `decision=answered`, `top_coverage >= 0.50`, regulation tags (`2020 (MCA)`), highlighted evidence, and per-chunk `Cov / Rerank / BM25 / Dense` scores. |
| 3. Typo recovery demo | Ask: `What is the attandnce requried in MCA?` | Normalizes `attandnce -> attendance`, `requried -> required` (`Why this answer` displays `Spell-normalized` badges) and answers accurately instead of abstaining. |
| 4. Out-of-scope refusal | Ask: `What is the cafeteria menu on Fridays?` | Cleanly abstains (`"I don't know. The public documents do not cover this."`), displays nearest indexed topics, suggested questions, and which SRMIST office to contact. |
| 5. Compare Mode (side-by-side) | Toggle `Compare mode` ON, select `Keyword only`, `Hybrid`, `Hybrid + reranker`, ask: `Within how many days can students apply for revaluation after results?` | Renders 3 side-by-side cards showing answers, source badges, calibrated confidence, latency (`~8–25 ms`), and per-config `Why this answer`. |
| 6. Evaluation & Failure Explorer | Open `Evaluation` tab -> select `Config` / `Category`, click any failed row, click `Download CSV` | Opens `#failure-inspector-panel` with expected evidence vs retrieved chunks + cause, alongside Fair Baselines (`n=86`), Neural Diagnosis (`n=43`), and Robustness (`n=76`) tables. |

---

## 2-Minute Screen-Recording Script

- **[0:00 – 0:20] Problem & Interface:** Show Chat tab (`Unofficial student project` badge, public docs notice). Explain: students face scattered 80+ KB policy PDFs where guessing breaks trust.
- **[0:20 – 0:45] Grounded Citation + Typo Recovery:** Select `2020 admission`, run Prompt 1 (`minimum attendance`), show inline `[1]` passage highlight. Then run Prompt 3 (`attandnce requried` typo) and open `Why this answer` to highlight spell-normalization + threshold gates + chunk scores.
- **[0:45 – 1:10] Honest Refusal:** Run Prompt 4 (`cafeteria menu on Fridays`) to demonstrate `coverage < 0.50` abstention with helpful office contacts instead of hallucinating.
- **[1:10 – 1:35] Side-by-Side Compare Mode:** Click `Compare mode`, ask Prompt 5 (`revaluation`), show `Keyword only` vs `Hybrid` vs `Hybrid + reranker` side-by-side latency, confidence, and evidence.
- **[1:35 – 2:00] Evaluation & Scientific Rigor:** Switch to `Evaluation` tab -> point out `Fair Baselines` (`0.05` vs `0.30` / `0.12` fabrication), `Neural Truncation Diagnosis` (`82.1% -> 0.6%`), click one failed case in the Interactive Explorer to inspect expected vs retrieved chunks, and mention **100/100 Lighthouse Accessibility**.

---

## 5-Minute Presentation Script

1. **Minute 1 — Problem & Guardrails:** Explain why generic campus chatbots fail (hallucinations, no citations, prompt injections inside uploaded PDFs, batch-specific curriculum drift across 2020 vs 2024 regulations). Highlight offline-first (`$0`, `<20 ms/q`) design plus strict Gemini fallback.
2. **Minute 2 — Live Walkthrough (Chat + Why + Typo + Refusal):** Demo Prompts 1, 2, 3, and 4 sequentially in Chrome (`localhost:8001`), pausing on `Why this answer` so reviewers see coverage/rerank scores against the `0.50` / `0.20` abstain thresholds and conflict detection when regulations disagree (`>10` marks vs `>10%`).
3. **Minute 3 — Live Compare Mode:** Turn on `Compare mode`, compare `Keyword only` vs `Hybrid` vs `Hybrid + reranker`, explaining Reciprocal Rank Fusion (`RRF`) + coverage/bigram reranking.
4. **Minute 4 — Empirical Findings & Negative Results (`Evaluation` Tab):** Walk through:
   - Chunking impact (`0.10 -> 0.87`, `p=0.0005`).
   - Fair Baselines (`Strict No-RAG` prompt artifact `0.00`, `Permissive No-RAG` `0.30` fabrication, `Full-Doc` `1.23M` tokens + `0.12` fabrication vs Chunked RAG `0.05`, `p=0.0040`).
   - Neural Diagnosis (`82.1%` MiniLM truncation fixed by `150`-word sentence packing + BM25 RRF -> `0.97` held-out recall; CrossEncoder negative result).
   - Error Analysis v2 + CSV Export.
5. **Minute 5 — Limitations & Engineering Standards:** State honestly what is **NOT YET VALIDATED** (human judge agreement) or **NOT YET RUN** (classmate SUS, LLM robustness, remaining `5/8` manifest PDFs), plus CI gate (`scripts/ci_check.py`) and privacy/licensing discipline.

---

## 10 Panel Q&A (Grounded in Code & Real Results)

1. **Q1: Why not just stuff the whole SRM PDF into Gemini's 1M context window instead of chunking?**  
   *A:* We tested that exact baseline (`Single Full-Doc LLM`, `results/fair_baselines.md`). Accuracy is similar (`0.83` vs `0.85`, `p=0.897`), but feeding full 84 KB docs used **14.2x more tokens** (`1,232,384` vs `87,021`) and significantly **more than doubled wrong claims** (`0.12` vs `0.05` fabrication, `p=0.0040`) due to clause mix-ups inside long documents (Error Analysis v2 Example 5).
2. **Q2: Why did your original No-RAG baseline score `0.00`?**  
   *A:* `NO_RAG_SYSTEM` instructed Gemini *"Do not invent specific numbers... say I don't know."* At `temp=0.0`, it obeyed and refused `71/71` answerables. Adding a permissive general-knowledge baseline dropped refusal from `1.00` to `0.75` on answerables and exposed `0.03` accuracy with `0.30` fabrication.
3. **Q3: Why did `MiniLM` underperform `TF-IDF+SVD` / `BM25` at first?**  
   *A:* Empirical diagnosis (`results/neural_diagnosis.md`) showed **`82.1%` (`69/84`)** of paragraph chunks exceeded `all-MiniLM-L6-v2`'s 256-token limit (up to 438 tokens). Packing sentences into `max_words=150` (`0.6%` truncation) plus fusing `BM25 + MiniLM` via RRF raised held-out recall (`n=43`) from `0.86` to **`0.97`** (`p=0.0280`).
4. **Q4: Did tuning on golden questions cause overfitting?**  
   *A:* No — neural ablation parameters were evaluated on a stratified `seed=42` **43 tune / 43 held-out** split (`src/diagnose_neural.py`), and final comparisons report held-out metrics only.
5. **Q5: Why did `CrossEncoder` also do worse here?**  
   *A:* `ms-marco-MiniLM-L-6-v2` is trained on open web passages, so it penalizes terse academic codes like `R.8.3` or `M.C.A` clauses, hurting held-out recall (`0.83`) while running ~45x slower (`909 ms/q` vs `~20 ms/q`).
6. **Q6: How did you raise typo accuracy from `0.11` to `0.78` without corrupting valid domain words?**  
   *A:* `src/normalize.py` builds the vocabulary **only from high-frequency indexed corpus terms (`freq >= 3`)**, enforces shared initial letter or missed-prefix rules + Damerau-Levenshtein distance (`<=1` for <=6 chars, `<=2` for >6) + character 3-gram tie-breaking, and guards against overwriting real corpus stems — preserving `0.90` clean accuracy cleanly.
7. **Q7: How do you prevent prompt injection from malicious text inside uploaded documents?**  
   *A:* `src/guard.py` strips regex-matched injection directives (`INJECTION_PATTERNS`) and control characters (`sanitize_document_text`) **before** sentence extraction or LLM prompt formatting (`<context>` / `<full_document>` data framing). Measured injection defense is `1.00 [1.00, 1.00]` on `n=10` synthetic fixtures.
8. **Q8: What is your statistical evidence that Hybrid RAG actually improved over the baseline?**  
   *A:* On `n=71` answerables, paragraph chunking improved `answer_acc` over fixed-window BM25 by `+0.775 [+0.676, +0.873]` (`p=0.0005`). Across `n=15` out-of-scope queries, we explicitly flag insufficient statistical power (~`+/-25 pp` CIs) when small deltas (`0.80` vs `1.00`) have `p >= 0.05`.
9. **Q9: How trustworthy is your `4.67/5` LLM-as-Judge score?**  
   *A:* Right now it is **explicitly marked NOT YET VALIDATED against human scores** across the UI, README, and reports until the 15-row blinded `data/hand_scores_template.csv` sheet is scored and checked via Spearman correlation + MAE (`src/judge.py`).
10. **Q10: How can FindSRM deploy publicly without leaking copyrighted SRMIST PDFs or API keys?**  
    *A:* `.gitignore` and `.dockerignore` exclude `.env` and `data/raw_docs/*.pdf`, and `docs/DEPLOY_CHECKLIST.md` gives exact Hugging Face Spaces / Render deployment steps alongside the copyright choice (private demo vs runtime public-URL fetch vs guide approval).
