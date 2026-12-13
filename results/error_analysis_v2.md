# Error Analysis v2

Generated: 2026-12-13 15:32:57 UTC

## Failure Breakdown by System & Root Cause

| System | Failures / N | Breakdown by Root Cause |
|---|---:|---|
| Offline Extractive RAG (+ reranker) | 10 / 86 | `multi_fact_abstention`: 5, `out_of_scope_hallucination`: 3, `bad_retrieval_ranking`: 2 |
| LLM RAG (Hybrid + heuristic) | 11 / 86 | `wrong refusal (multi-fact)`: 6, `model ignored context`: 4, `wrong refusal`: 1 |
| Single Full-Doc LLM (top-1 doc) | 14 / 86 | `long_context_confusion_or_omission`: 9, `wrong_refusal`: 2, `citation_format_miss`: 2, `wrong_doc_selected`: 1 |
| Permissive No-RAG LLM | 79 / 86 | `refused_unknown_policy`: 53, `parametric_hallucination_wrong_fact`: 16, `out_of_scope_fabrication`: 10 |

## 5 Representative Failure Examples

### Example 1: Offline Extractive RAG (+ reranker) — `out_of_scope_hallucination`
- **Question (unanswerable):** What is the hostel curfew in-time for first year students?
- **Expected Source:** `none` (p.—)
- **Expected Evidence:** (unanswerable — expected I don't know)
- **Retrieved / Context:** mca_pg_regulations.md#13, examination-policy.md#33, mca_pg_regulations.md#30
- **Model Output:** b) The student has successfully completed the course requirements and has passed all the prescribed examinations in all the four semesters within a maximum period of FOUR years reckoned from the commencement of the first semester to which candidate was admitted. [1]
- **Lesson:** Domain-keyword overlap ('regulations', 'campus', 'students') cleared the 0.50 coverage gate even though the target facility rule does not exist in SRM academic circulars; LLM prompt discipline rejects it (`0.00` hallucination).

### Example 2: Offline Extractive RAG (+ reranker) — `bad_retrieval_ranking`
- **Question (numeric):** In SRMIST MCA Academic Regulations 2020 (page 1), what exact number, percentage, or duration applies to academic regulations master computer applications years?
- **Expected Source:** `mca_pg_regulations.md` (p.1)
- **Expected Evidence:** ACADEMIC REGULATIONS-2020 MASTER OF COMPUTER APPLICATIONS (M.C.A) Two Years (Full-Time) Learning Outcomes based Curriculum Framework (LOCF) FACULTY OF SCIENCE AND HUMANITIES SRM INSTITUTE OF SCIENCE AND TECHNOLOGY (Deemed to be University u/s 3 of UGC Act, 1956) Kattankulathur, Chengalpattu District 603203, Tamil Nadu,
- **Retrieved / Context:** mca_pg_regulations.md#7, mca_pg_regulations.md#2, mca_pg_regulations.md#8
- **Model Output:** R.2.0 Structure of the Master of Computer Applications (M.C.A) Programme R.2.1 Applicability of this Regulation: These regulations are applicable to M.C.A Programme offered from the Academic Year 2020 – 21. [1]
- **Lesson:** Relevant evidence appeared inside the top-10 RRF pool (`pool_size=10`), but heuristic bigram/coverage overlap ranked 3 higher-frequency boilerplate clauses above it; expanding top-k beyond 3 risks diluting faithfulness.

### Example 3: LLM RAG (Hybrid + heuristic, Gemini) — `wrong refusal (multi-fact)`
- **Question (multi-fact):** According to SRMIST Academic Calendar 2025-2026 (Faculty of Science & Humanities) (page 2), what is specified about note please, and in SRMIST Ordinance for Examinations (page 5), what is the official rule or procedure regarding provided condition maximum period prescribed passing?
- **Expected Source:** `academic-calendar-2025-2026-fsh.md` (p.2)
- **Expected Evidence:** Note: · Please don’t modify the columns.
- **Retrieved / Context:** academic-calendar-2025-2026-fsh.md (p.2) [academic-calendar-2025-2026-fsh.md#1], examination-policy.md (p.5) [examination-policy.md#4], academic-calendar-2025-2026-fsh.md (p.1) [academic-calendar-2025-2026-fsh.md#0]
- **Model Output:** I don't know. The public documents do not cover this.
- **Lesson:** Multi-fact queries span two separate documents or distant clauses; when only 3 chunks contain part A or part B, strict prompt instructions cause the LLM to abstain rather than give a partial answer.

### Example 4: LLM RAG (Hybrid + heuristic, Gemini) — `model ignored context`
- **Question (single-fact):** According to SRMIST Ordinance for Examinations (page 21), what is specified about students have brought hall ticket have?
- **Expected Source:** `examination-policy.md` (p.21)
- **Expected Evidence:** If any of the students who have not brought the Hall ticket, then have to approach the Chief Superintendent for getting the duplicate hall ticket after the payment of prescribed fees.
- **Retrieved / Context:** examination-policy.md (p.21) [examination-policy.md#20], examination-policy.md (p.22) [examination-policy.md#21], examination-policy.md (p.9) [examination-policy.md#8]
- **Model Output:** According to the SRMIST Ordinance for Examinations, students who have not brought their hall ticket have to approach the Chief Superintendent to obtain a duplicate hall ticket after paying the prescribed fees [1].
- **Lesson:** The retrieved chunk and page citation are accurate, but generative paraphrasing drops an exact keyword checked by the golden `facts` substring matcher (metric strictness vs semantic equivalence).

### Example 5: Single Full-Doc LLM (top-1 document) — `long_context_confusion_or_omission`
- **Question (procedural):** In SRMIST Ordinance for Examinations (page 8), what is the official rule or procedure regarding refund examination allowed candidate name withdrawn?
- **Expected Source:** `examination-policy.md` (p.8)
- **Expected Evidence:** Refund of examination fee shall not be allowed (a) When a candidate’s name is withdrawn for non-payment of ' college/Departmental dues.
- **Retrieved / Context:** examination-policy.md
- **Model Output:** Based on the provided document, refund of examination fees shall not be allowed when a candidate’s name is withdrawn on account of his/her rustication or expulsion from the Department/constituent College or withdrawal of character certificate for misconduct [examination-policy.md].
- **Lesson:** Feeding the entire ~84KB document consumes 14x more tokens (`1.23M` vs `87k`) and induces 'lost-in-the-middle' mismatches (`0.12` fabrication rate vs `0.05` for top-3 chunked RAG, `p = 0.0040`).

## Engineering Lessons Learned

1. Chunking & context precision beat raw context length: Chunked Hybrid RAG beats Single Full-Doc on fabrication (0.05 vs 0.12, p=0.004) at 93% lower token cost.
2. Permissive general-knowledge prompting cannot replace retrieval: 0.03 accuracy vs 0.30 fabrication rate confirms SRMIST rules are outside parametric LLM memory.
3. MiniLM required splitting paragraphs at <=150 words (reducing 82.1% truncation to 0.6%) plus RRF BM25 fusion to lift held-out recall from 0.86 to 0.97 (p=0.028).
4. Corpus-derived Damerau-Levenshtein + 3-gram normalization fixes typo collapse (0.11 -> 0.78 robustness acc) with zero clean-query regression (0.90 accuracy maintained).
5. Multi-fact synthesis across separate documents and unanswerable sample power (n=15) remain the main open research bottlenecks for v1.2.
