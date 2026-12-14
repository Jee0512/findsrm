# FindSRM Deployment Checklist (Hugging Face Spaces & Render)

> **Do NOT deploy publicly until you complete Step 3 (Copyright & Licensing Decision) below.**  
> Nothing has been deployed automatically.

---

## 1. How FindSRM Gets Its Index Without `data/raw_docs/`

1. **`data/raw_docs/*.pdf` is excluded from both Git and Docker** via `.gitignore` and `.dockerignore` (never committed or pushed).
2. At container startup, `app/api.py` runs `RAG()` -> `build_chunks("data/docs", strategy="paragraph")`, which builds paragraph chunks, BM25 statistics, TF-IDF + SVD (`dense`) vectors, and the `CorpusNormalizer` vocabulary directly in memory (`~150 ms`) from `data/docs/*.md` + `data/docs_manifest.csv`.
3. `Dockerfile` uses `requirements-ci.txt` by default (slim non-root `appuser` image without heavy PyTorch/CUDA weights), exposes `$PORT`, and probes `GET /health`.

---

## 2. Step-by-Step Hosting Options (Pick One)

### Option A: Hugging Face Spaces (Docker SDK — Free 2 vCPU / 16 GB RAM)
- [ ] Sign in at **https://huggingface.co/new-space**.
- [ ] Set **Space name**: `findsrm`, **SDK**: `Docker` (`Blank`), **Hardware**: `CPU basic (Free)`.
- [ ] Choose **Visibility**: start as **Private** until your copyright decision is finalized.
- [ ] Connect/push the repository contents (`app/`, `src/`, `static/`, `results/`, `data/docs/`, `data/docs_manifest.csv`, `Dockerfile`, `.dockerignore`, `requirements-ci.txt`) — verify `git status -sb` shows **no `.env`** and **no `data/raw_docs/`**.
- [ ] Under Space **Settings -> Variables and secrets**:
  - Public Variable: `PORT` = `7860`
  - Public Variable (`Offline $0 mode`): `RAG_OFFLINE` = `1`, `LLM_PROVIDER` = `none`
  - _Optional Live Gemini mode:_ `RAG_OFFLINE` = `0`, `LLM_PROVIDER` = `gemini`, `LLM_MODEL` = `gemini-3.5-flash-lite`, **Repository Secret** `GEMINI_API_KEY` = _(your key)_
- [ ] Wait for `Factory rebuild` -> verify `https://<user>-findsrm.hf.space/health` returns `200 OK` -> paste URL into the `[LIVE DEMO LINK]` slot at the top of `README.md`.

### Option B: Render (Free Web Service — Docker, 512 MB RAM)
- [ ] Sign in at **https://dashboard.render.com** -> **New + -> Web Service**.
- [ ] Connect GitHub repository `Jee0512/findsrm` (`main` branch), select **Language/Runtime: Docker**, **Instance Type: Free**.
- [ ] Set **Health Check Path**: `/health`.
- [ ] Under **Environment Variables**, set `RAG_OFFLINE=1` (or `0` + `LLM_PROVIDER=gemini` + `LLM_MODEL=gemini-3.5-flash-lite` + `GEMINI_API_KEY` secret) and `RATE_LIMIT_MAX=20`.
- [ ] Deploy and confirm `/health` passes (`Render` injects `PORT` automatically and `Dockerfile` binds `0.0.0.0:${PORT:-8001}`).

---

## 3. Copyright & Licensing Decision Required From You

- Your **MIT license** covers **your source code** (`src/`, `app/`, `static/`, `tests/`, `scripts/`), **not** institutional text authored by SRMIST.
- Even without `data/raw_docs/*.pdf`, `data/docs/*.md` contains verbatim extracted regulation text (~84 KB `examination-policy.md`, ~40 KB `mca_pg_regulations.md`).
- **Choose ONE before setting any deployment to Public:**
  1. **Private Demo Space (Recommended for Viva/Portfolio Review):** Keep the Space **Private** and share preview link/screen recording during interviews or Monday viva while retaining `data/docs/*.md` for full-fidelity answers.
  2. **Public Space with Runtime URL Bootstrap:** Exclude institutional `.md` files from the public container/repo and run a startup script that fetches SRMIST's own public URLs listed in `data/docs_manifest.csv` into ephemeral container `/tmp/docs` at boot time so you do not redistribute institutional text.
