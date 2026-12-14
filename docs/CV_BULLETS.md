# FindSRM — Resume Bullets & LinkedIn Summary

> Every metric below comes strictly from committed JSON evaluation runs in `results/` with exact sample sizes (`n`). Items **NOT YET RUN** or **NOT YET VALIDATED** (`LLM-as-Judge`, `SUS usability study`, `Tanglish/Tamil` robustness) are excluded so nothing is overclaimed.

---

## 4 Resume Bullets

1. **Built and benchmarked an offline-first Hybrid RAG assistant (BM25 + SVD/MiniLM RRF + FastAPI)** over SRMIST academic regulations, improving golden answer accuracy from **`0.10 [0.04, 0.17]` to `0.90 [0.83, 0.97]`** (`n=71` answerables, paired bootstrap `p = 0.0005`, `19.5 ms/q`) while adding batch/regulation disambiguation and cross-document conflict detection.
2. **Designed controlled LLM grounding experiments (`gemini-3.5-flash-lite`, `n=86` queries with 95% bootstrap CIs)** comparing Strict/Permissive No-RAG, Single Full-Doc (`1.23M` tokens), and Chunked RAG (`87k` tokens), showing Chunked RAG cuts wrong non-abstained claims from **`0.30` (Permissive No-RAG, `p=0.0005`) and `0.12` (Full-Doc, `p=0.0040`) down to `0.05` at 92.9% lower token volume**.
3. **Diagnosed and fixed two empirical retrieval failures on held-out and robustness benchmarks:** cut `MiniLM` >256-token chunk truncation from **`82.1%` to `0.6%`** and added `BM25 + MiniLM` RRF to lift held-out recall (`n=43`) from **`0.86 -> 0.97`** (`p=0.0280`), and built a corpus-vocabulary Damerau-Levenshtein normalizer that raised typo accuracy (`n=22`) from **`0.11 -> 0.78`** (`p<0.05`, overall robustness `0.62 -> 0.82`, `n=76`) with **`1.00`** synthetic injection defense (`n=10`).
4. **Shipped an accessible evaluation and explainability web UI** featuring streaming SSE answers, 2–3-config side-by-side **Compare mode**, chunk-score / threshold **"Why this answer"** traces, and an **Interactive Failure Explorer** with CSV export, passing **100 / 100 Google Lighthouse Accessibility** and an automated **96-test CI regression suite**.

---

## 3-Line LinkedIn Project Description

Built **FindSRM**, an offline-first Hybrid RAG QA system and evaluation suite for university regulations (`n=86` golden + `n=76` robustness queries), lifting accuracy from `0.10` to **`0.90`** (`p=0.0005`, `19.5 ms/q`) offline and cutting LLM fabrications vs permissive No-RAG (`0.30 -> 0.05`) and full-document context (`0.12 -> 0.05`, `-92.9%` tokens).  
Diagnosed `82.1%` MiniLM chunk truncation on a held-out split (`0.86 -> 0.97` recall via `150`-word packing + BM25 RRF), fixed typo fragility (`0.11 -> 0.78` via corpus edit-distance normalization), and shipped an interactive Compare + Failure Explorer FastAPI UI (**100/100 Lighthouse Accessibility**).
