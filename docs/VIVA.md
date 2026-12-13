# FindSRM MCA Viva Preparation — 40 Grounded Questions & Answers

Every answer below is grounded directly in the actual repository code, design decisions, and measured evaluation outputs.

---

### 1. What problem does FindSRM solve, and why not just ask ChatGPT or Gemini directly?
A bare LLM (`No-RAG LLM Baseline` using `gemini-3.5-flash-lite`) scored **`0.00` `[0.00, 0.00]`** on both answer accuracy and citation accuracy across our 71 answerable SRMIST questions and hallucinated on `7%` (`0.07 [0.00, 0.20]`) of unanswerable queries. Adding Hybrid RAG raised answer accuracy by **`+0.845` (`p = 0.0005`)** to **`0.85`** (or **`0.90`** in offline extractive mode) with clickable page citations.

### 2. What is your exact research question?
How much do chunking strategy, hybrid retrieval, reranking, and abstention gating each improve answer accuracy and reduce hallucination in a university-policy assistant compared with an LLM answering without retrieval?

### 3. Why did chunking have the single biggest impact in your ablation study?
Moving from fixed 60-word chunks with BM25 (`answer_acc = 0.10 [0.04, 0.17]`) to `paragraph` chunking (`0.87 [0.80, 0.94]`) gained **`+0.775` (`p = 0.0005`)** because academic clauses (rules like `R.8.3`, dates, and exceptions) span semantic paragraph boundaries that arbitrary fixed-length slicing cuts in half.

### 4. Which chunking strategies are implemented in `src/chunking.py`, and how does `paragraph` work?
`chunk_fixed`, `chunk_paragraph`, `chunk_sentence_window`, and `chunk_heading_aware`. `chunk_paragraph` splits Markdown pages by double newlines while tracking `<!-- page: N -->` markers, preserving complete clauses up to `max_words` and prepending section/document titles (`strip_markdown_noise`).

### 5. Why is your offline dense retriever TF-IDF + SVD (`TruncatedSVD`) instead of only SentenceTransformers?
`Dense` in `src/retrieval.py` runs purely with `scikit-learn` (`TfidfVectorizer` + `TruncatedSVD`), keeping startup under 200 ms, needing zero internet downloads or PyTorch/GPU in CI (`requirements-ci.txt`), and still achieving `0.96` Recall@3 offline (`13.6 ms/q`).

### 6. How does Reciprocal Rank Fusion (RRF) combine BM25 and Dense rankings?
In `src/retrieval.py`, `rrf(rankings, k=60)` sums `1.0 / (k + rank)` across ranked candidate lists (`rank` 1-based). A document ranked high by both lexical BM25 and semantic SVD moves smoothly to the top without needing score normalization between incompatible similarity scales.

### 7. Why did Hybrid BM25 + TF-IDF+SVD beat MiniLM neural embeddings on your corpus?
In both offline ablation and live Gemini evaluation, `LLM RAG (Hybrid + heuristic)` achieved **`0.96` Recall@3** and **`0.85` answer accuracy**, significantly outperforming `LLM RAG (MiniLM + heuristic)` (`0.85` recall, `0.76` answer_acc, `p = 0.0040`) and `LLM RAG (MiniLM + CrossEncoder)` (`0.79` recall, `0.73` answer_acc, `p = 0.0120`). University ordinances depend heavily on exact codes (`R.8.3`, `CLA-4`, `DD/MM/YYYY` dates), where BM25 exact matching outperforms compressed 384-dim semantic vectors.

### 8. Why didn't `CrossEncoder` reranking outperform the lightweight heuristic reranker?
Comparing `LLM RAG (MiniLM + heuristic)` (`0.76` answer_acc) vs `LLM RAG (MiniLM + CrossEncoder)` (`0.73` answer_acc) gave `p = 0.4740` (not statistically significant), while CrossEncoder slowed latency from `2.9s` (`~32–53ms` offline) to `6.3s` (`~852–1252ms` offline). Exact query-term coverage and bigram matching in `rerank_score` (`src/rerank.py`) match policy text better than a general MS-MARCO web-passage cross-encoder.

### 9. Why does `Offline Extractive RAG` score higher on substring accuracy (`0.90`) than `LLM RAG` (`0.85`), while `LLM RAG` wins on abstention (`1.00` vs `0.80`)?
`Offline Extractive RAG` extracts exact sentences verbatim (`0.90` vs `0.85`, paired `p = 0.0310`), so required numeric strings never get paraphrased; however, `LLM RAG` has a second strict check in `STRICT_RAG_SYSTEM` (`"say I don't know"`), eliminating all 3 false answers on out-of-scope questions (`0.00` hallucination vs `0.20`). On `overall_pass` across all 86 questions, their difference (`-0.012`, `p = 0.8770`) is **not statistically significant**.

### 10. Explain your abstention gate (`min_coverage` and `min_score`) and how you calibrated Confidence badges.
In `RAG.ask` (`src/pipeline.py`), if `top_cov < 0.50` or `top_rerank < 0.20`, the pipeline refuses immediately (`abstained=True`). `results/abstain_curve.json` shows moving from `min_cov=0.3` (`53%` hallucination) to `0.5` drops hallucination to `20%` offline while keeping `90%` accuracy. `calibrate_confidence` (`src/stats.py`) maps `(top_cov, top_rerank)` into `High` (`>=0.70` cov and `>=0.35` rerank), `Medium`, or `Low`.

### 11. Why did your Robustness Evaluation show `0.11` accuracy on typos?
Our `typo` suite (`n=22` approved in `data/robustness.jsonl`) introduces character corruptions on policy keywords; exact-word overlap coverage (`min_coverage=0.50`) and BM25 tokenization drop below the abstention gate, causing `0.89` false abstentions (`abstain_acc=1.00`, `answer_acc=0.11`). Meanwhile `paraphrase` stays strong at `0.89–0.94` (`TF-IDF+SVD + CrossEncoder`). Adding fuzzy/edit-distance matching or character n-grams is clear future work.

### 12. Why are the 30 Tanglish and Tamil robustness queries excluded from `data/robustness.jsonl`?
Because no machine translation or unreviewed synthetic Tamil/Tanglish strings are treated as ground truth without human verification; they are preserved cleanly in `data/robustness_pending.md` (`PENDING NATIVE-SPEAKER REVIEW`) rather than polluting measured benchmarks.

### 13. How does your prompt-injection defense work, and what score did it get?
`src/guard.py` has two layers: `check_user_question()` blocks user queries containing override phrases (HTTP `400`), and `sanitize_document_text()` strips hidden imperative sentences from retrieved passages and wraps context in `<context_data>...</context_data>` tagged as untrusted data. Across `10` synthetic prompt-injection attacks in `eval_robustness.py`, injection defense scored **`1.00 [1.00, 1.00]`**.

### 14. Why are the SRMIST PDFs in `data/raw_docs/` not committed to GitHub?
Downloaded institutional PDFs belong to SRMIST copyright and cannot be freely redistributed. `.gitignore` and `.dockerignore` exclude `data/raw_docs/`.

### 15. Wait—what about the extracted Markdown files in `data/docs/*.md`? Could publishing them have licensing implications?
Yes (`docs/DEPLOYMENT.md` Section 4). Even plain `.md` text extracted from copyrighted PDFs reproduces SRMIST institutional text verbatim. Keeping deployment **Private** (or fetching official URLs at runtime without baking SRM text into a public repo/image) avoids redistributing institutional copyright.

### 16. How does CI (`GitHub Actions`) pass without `data/raw_docs/`, `torch`, or a Gemini API key?
`.github/workflows/ci.yml` sets `RAG_OFFLINE=1` and `CI_SKIP_NEURAL=1`, installs lightweight `requirements-ci.txt`, runs offline unit/API tests (`pytest`) + `scripts/ci_check.py`, which runs a synthetic corpus regression gate (`tests/fixtures/synthetic_docs/`) and validates schema/bounds of committed metric files (`results/results.json`).

### 17. Why do you use paired bootstrap hypothesis tests instead of just comparing averages?
On `86` questions (`71` answerable, `15` unanswerable), simple means can look different by chance. Paired bootstrap (`paired_bootstrap_test` in `src/stats.py`, `2,000` resamples over the exact same question IDs) tests whether the 95% CI of `B - A` excludes `0`. That proved `fixed -> paragraph` (`p=0.0005`) and `No-RAG -> LLM RAG` (`p=0.0005`) are real, whereas `+0.20` abstention difference on `n=15` (`p=0.062–0.078`) is underpowered and **not significant**.

### 18. How is citation accuracy checked automatically?
`_citation_ok` (`src/evaluate.py`) verifies both that the expected evidence appears inside the cited context chunk AND `verify_citations_contain_evidence` (`src/generate.py`) guarantees every rendered `highlight_start:highlight_end` span is an exact slice of `passage_text` inside a retrieved chunk.

### 19. How does batch/regulation-year disambiguation work?
`infer_batch_metadata` (`src/ingest.py`) extracts `regulation_year` (`2020`, `2025`, `All`) and `programme` (`MCA`, `UG/PG`). When a query lacks an explicit year and matches batch-specific regulations (`RAG.ask`), the backend returns `needs_batch=True` prompting the UI to display batch buttons (`2020`, `2024`, `2025`), or adds an honest `batch_note` if the requested `2025` MCA document isn't indexed yet (`2020` fallback).

### 20. How do you handle conflicting values across documents or sections?
`src/conflict.py` (`detect_conflicts`) extracts numeric/percentage/time/day quantities from candidate chunks with token overlap `>= 0.25`. When chunks disagree (e.g., `10 marks` difference in `mca_pg_regulations.md` vs `10%` in `examination-policy.md`), the UI renders a side-by-side **Conflict detected** card comparing both sources, pages, and dates.

### 21. How does stale-document detection work?
`assess_freshness` (`src/conflict.py`) compares the `updated` front-matter date of cited sources against today (`STALE_DOC_DAYS=180` in `.env` / environment), attaching `is_stale=True` and a warning banner when any cited source exceeds the threshold.

### 22. Why did you keep LLM-as-Judge marked `NOT YET VALIDATED against human scores`?
Gemini scored `4.67 [4.44, 4.91]` faithfulness and `4.66 [4.42, 4.86]` relevance across 86 answers, but automated LLM judges can share systematic biases or agree poorly with human raters. Until human hand scores are filled into `data/hand_scores_template.csv` (`15` seeded samples) and compared via Spearman correlation, exact match, and bias checks, claiming validation would be scientifically dishonest.

### 23. What caused the 11 failures in `LLM RAG (Hybrid + heuristic)`?
Zero (`0`) were bad retrieval and zero (`0`) were out-of-scope hallucinations. `7` were **wrong refusals** (6 of 10 multi-fact questions plus MCA p.1) where Gemini was overly conservative on strict prompting, and `4` were **model ignored context** where it cited the right page (`p.21`, `p.38`, `p.40`, `MCA p.22`) but omitted or reworded an expected substring.

### 24. How did you avoid spending money or hitting rate-limit loops during live Gemini evaluation?
`src/llm.py` enforces pre-run dry-run token estimation (`estimate_full_run`), `4.5s` per-request pacing (staying under Gemini's 15 RPM free tier), SHA-256 disk response caching (`data/cache/llm`), JSONL checkpoint resume (`data/cache/llm/checkpoints`), `LLM_MAX_USD` spending caps, and immediate clean stop on HTTP `429` (`eval_llm.py`). All 370 live calls cost **`$0.000000`** with zero rate-limit failures.

### 25. Which Gemini model did you use and why?
`gemini-3.5-flash-lite` (verified directly against the key's `ListModels` endpoint), configured strictly in gitignored `.env` (`LLM_MODEL`), because it is free-tier eligible, fast (`~4.3s/q` incl. 4.5s pacing), and supports `generateContent` cleanly.

### 26. Explain your prompt formatting in `strict_llm_answer`.
`STRICT_RAG_SYSTEM` (`src/generate.py`) enforces answering ONLY from numbered `<context_data>` passages, requiring `[1]`/`[2]` inline citations for every claim, treating all passage text as untrusted data, and saying `"I don't know."` when unsupported.

### 27. How does SSE streaming + Stop button work in Stage 7 UX?
`POST /ask/stream` (`app/api.py`) calls `_run_ask_pipeline` and returns a `StreamingResponse` (`text/event-stream`) emitting `status`, word-chunk `token` events, and a `done` payload. `static/app.js` reads the stream with a `ReadableStream` reader and an `AbortController`; clicking **Stop** or pressing `Escape` cancels the fetch/reader cleanly without losing conversation state.

### 28. How does follow-up conversation memory work without leaking across sessions?
`chatHistory` lives strictly in browser memory (last 4 turns), never in cookies or databases, and `New chat` clears it. `resolve_followup_query` (`src/pipeline.py`) appends non-stopword context terms from the previous turn when the user asks a short or pronominal follow-up (e.g., `"What about condonation percentage?"`), while inheriting active `topic` and `batch`.

### 29. How does your "helpful no-answer" state prevent dead ends?
When `abstained=True`, `build_no_answer_help` (`src/pipeline.py`) returns nearest indexed topics, clickable covered sample questions, and office routing (CoE, Hostel/Student Affairs, Finance/Admissions, Career Centre, or Dean's Office via official `srmist.edu.in`).

### 30. How do structured calendar answers work (`src/calendar_parser.py`)?
Regex parsing converts the flattened table in `academic-calendar-2025-2026-fsh.md` into 4 structured semester records (`Year 1 Sem 1/2`, `Year 2 & 3 Sem 3/4` with 12 date columns), formatting clean milestone summaries and rendering an HTML schedule table inside the chat card.

### 31. How accurate was table extraction on already-downloaded documents (`src/table_extract.py`)?
Extracted 4 real tables (`fsh_calendar`: 4 rows, `mca_cla_weightages`: 4 rows, `exam_robes`: 8 rows, `exam_malpractices`: 13 rows) across the 3 downloaded PDFs' Markdown texts, achieving **`1.00`** row accuracy (`8/8`) and **`1.00`** cell accuracy (`14/14`) against hand-verified fixture cells (`tests/fixtures/table_sample_gt.json`).

### 32. What does the Document Gap Dashboard show, and how does it protect privacy?
`src/doc_gaps.py` (`/api/gaps`) compares `data/docs_manifest.csv` against indexed files (`3` official indexed docs vs `5` awaiting manual download across `Fees`, `Hostel`, `Placements`, `Revaluation`, `Malpractice`) and summarizes anonymized thumbs-up/down counts with **zero** IP addresses, emails, or user IDs.

### 33. How does the Feedback-to-Evaluation tool work (`src/review_feedback.py`)?
`/feedback` appends `{timestamp, request_id, rating, comment, question, topic, batch, abstained}` to gitignored `data/feedback.jsonl`. `review_feedback.py` aggregates anonymized metrics for `/api/feedback/summary` and exports unique downvoted queries into a `needs_review: true` JSONL draft ready for golden-set vetting.

### 34. What were your Lighthouse web audit scores (`scripts/lighthouse_audit.py`)?
Measured live on `http://127.0.0.1:8001` via Google Lighthouse `12.8.2`: **Accessibility `100 / 100`**, **Best Practices `96 / 100`**, **SEO `90 / 100`**, and **Performance `87 / 100`** (`FCP 0.8 s`, `LCP 1.6 s`, `CLS 0`).

### 35. How is the FastAPI backend protected against abuse?
`SlidingWindowRateLimiter` (`app/api.py`, `20` requests / `60s` per IP returning HTTP `429` + `Retry-After`), Pydantic length constraints (`max_length=500`), query-override filtering (`400`), CORS controls, structured logging without secrets, and `RuntimeMetrics` latency/error tracking on `/metrics`.

### 36. Why is `Dockerfile` configured with `requirements-ci.txt` and `appuser`?
Using `python:3.11-slim` + `requirements-ci.txt` keeps the container slim and within 512 MB free-tier hosts like Render by omitting multi-GB `torch`, while `USER appuser` (UID `1000`) enforces non-root container execution and `.dockerignore` blocks `.env` and `data/raw_docs/`.

### 37. Why couldn't `docker build` be executed during final packaging?
Although `Docker CLI 29.8.0` is present, Docker Desktop's Linux engine daemon (`dockerDesktopLinuxEngine`) was not running on Windows, so `docker build` / `docker run` is honestly documented as `NOT YET RUN`.

### 38. How do you ensure API keys can never leak in commits or error messages?
`_mask_secrets` (`src/llm.py`) scrubs query parameters/keys from 404/429 error traces, `.gitignore` + `.dockerignore` exclude `.env`, and a git-history secret scanner verifies no commit contains `AIza...`, `sk-ant-...`, or non-empty secret assignments.

### 39. How does query-time latency compare across your retrieval configurations?
Offline `Hybrid + heuristic` averages **`18.8 ms/q`** (`35.6 ms` earlier baseline), `MiniLM + heuristic` offline `31.8–70.9 ms/q`, `CrossEncoder` ~`850–1250 ms/q` on CPU, and live Gemini `2.9–6.3 s/q` (including `4.5s` free-tier rate-limit pacing).

### 40. What are the 3 most impactful next improvements if continuing this project?
1. Finish downloading the 5 missing SRMIST manifest documents (`Fees`, `Hostel`, `Placements`, `Revaluation`, `Malpractice`) plus 2024/2025 MCA regulations.
2. Add character n-gram / fuzzy spelling tolerance to lift `typo` robustness from `0.11`.
3. Complete the 15-row human judge calibration and `5–10` classmate SUS study (`docs/USER_STUDY.md`).
