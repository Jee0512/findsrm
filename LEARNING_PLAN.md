# January Plan (31 days): understand it, then upgrade it

Rule: each day, **read the code first, predict the output, run it, then change one thing**.
Keep a `notes.md`; write one line per day on what you learned. Commit to GitHub daily.

## Week 1: Understand the baseline (Jan 1-7)
| Day | Task |
|---|---|
| 1 | Run everything. Read `README.md`. Draw the pipeline on paper: docs -> chunks -> retrieve -> answer |
| 2 | `ingest.py`: change chunk size/overlap, re-run eval, note what moves |
| 3 | `retrieval.py` BM25: derive the formula, change k1 and b |
| 4 | Dense/LSA: what is an embedding? Change `dims`. Compare to BM25 on failures |
| 5 | RRF + reranker: why fuse rankings? Print the top 10 for 3 queries before/after |
| 6 | `pipeline.py`: abstain logic. Tune `min_coverage`, plot hallucination vs answer_acc |
| 7 | Review day: explain the whole system aloud in 5 minutes (record it) |

## Week 2: Real data + golden set (Jan 8-14)
| Day | Task |
|---|---|
| 8-9 | Choose real domain, collect 15-30 documents (your university rules, a government act, etc.) |
| 10-11 | Clean text, run ingestion, inspect every chunk for bad splits |
| 12-14 | Write 60+ golden questions (include 15 unanswerable and 10 multi-fact). This is your most valuable asset |

## Week 3: Real models + experiments (Jan 15-21)
| Day | Task |
|---|---|
| 15-16 | Swap in `sentence-transformers` embeddings; compare against LSA |
| 17-18 | Plug in an LLM generator; compare extractive vs LLM on faithfulness |
| 19 | Add cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2`) |
| 20-21 | Add LLM-as-judge for faithfulness and relevance (or RAGAS). Compare with your proxy metric |

## Week 4: Production + report (Jan 22-31)
| Day | Task |
|---|---|
| 22-23 | Logging (latency, tokens, cost) in the API; Qdrant or pgvector instead of in-memory |
| 24 | Dockerize, test the container, deploy demo (Hugging Face Spaces or Render) |
| 25-26 | Final experiment grid, error analysis: categorize the 10 worst failures |
| 27-28 | Write report: problem, architecture, experiments table, failure analysis, limitations |
| 29 | README polish, architecture diagram, 2-minute demo video |
| 30 | Viva prep: 20 likely questions (why BM25? why RRF? how do you measure hallucination?) |
| 31 | Buffer / submission |

## Viva questions to master
Why hybrid search? What is MRR? How does BM25 weigh term frequency vs rarity? What does chunk overlap fix?
How do you detect hallucination? What are the limits of your golden set? How would you scale to 1M documents?
