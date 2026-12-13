# FindSRM Deployment Guide (Free Hosting + Secrets + Licensing)

> **Do NOT deploy publicly until you have reviewed Section 4 (Copyright & Licensing) and confirmed your choice.**

---

## 1. Security & Data Boundaries in Container Builds

1. **Secrets are never baked into git or Docker:**
   - `.gitignore` and `.dockerignore` both block `.env`, `.env.*` (except `.env.example`), `data/cache/`, and `results/llm_usage.jsonl`.
   - `Dockerfile` runs as non-root `appuser` (UID `1000`), binds `0.0.0.0:${PORT:-8001}`, and includes a `/health` Docker `HEALTHCHECK` alongside per-IP rate limiting (`RATE_LIMIT_MAX=20` per `60s`), privacy notice (`/privacy`), and `"Unofficial student project"` footer.
   - `.env.example` lists safe defaults (`LLM_PROVIDER=none`, `RAG_OFFLINE=1`) with empty API-key placeholders.

2. **SRMIST PDFs (`data/raw_docs/`) are never included:**
   - Both `.gitignore` and `.dockerignore` exclude `data/raw_docs/`.
   - The slim Docker build (`REQ_FILE=requirements-ci.txt`, default) omits multi-GB PyTorch/CUDA packages so free-tier containers stay fast and within RAM/disk caps.

---

## 2. How the Index Works Without `data/raw_docs/`

FindSRM never reads `data/raw_docs/*.pdf` at web-serving runtime:
- `app/api.py` instantiates `RAG()`, which calls `build_chunks("data/docs", strategy="paragraph", include_samples=False)` in `src/ingest.py`.
- That rebuilds the paragraph chunks, BM25 inverted statistics, and TF-IDF + SVD (`dense`) vectors directly in memory (~150 ms) from lightweight plain Markdown files (`data/docs/*.md`) + manifest (`data/docs_manifest.csv`), or you can persist/commit a **prebuilt serialized index JSON/pickle** or run `python -m src.add_docs` inside an entrypoint/init hook after downloading public URLs at boot time.
- **No prebuilt binary blob is required** unless startup latency needs to skip SVD fit (~0.15s); rebuilding from Markdown or runtime fetch keeps builds clean and reproducible.

---

## 3. Exact Steps to Deploy on Free Hosts

### Option A: Hugging Face Spaces (Docker SDK — Recommended Free Tier, 16 GB RAM / 2 vCPU)

1. Push your chosen deployment branch/repo to GitHub (`https://github.com/Jee0512/findsrm`) or prepare to push to HF Spaces remote.
2. Open **https://huggingface.co/new-space** while signed in:
   - **Owner:** your HF username
   - **Space name:** `findsrm` (choose **Private** first if testing or pending licensing decision!)
   - **License:** `mit` (for your code only; see Section 4 regarding institutional PDFs/text)
   - **Select the Space SDK:** **Docker** -> **Blank** template
   - **Hardware:** **CPU basic (2 vCPU, 16 GB RAM — Free)**
   - Click **Create Space**.
3. In the Space repository **Files** tab (or via `git push hf main`), ensure the container files (`Dockerfile`, `.dockerignore`, `app/`, `src/`, `static/`, `results/`, `data/docs/`, `data/docs_manifest.csv`, `requirements-ci.txt`) are pushed — **never** `.env` or `data/raw_docs/`.
4. Open Space **Settings** -> **Variables and secrets**:
   - **Public Variable:** `PORT` = `7860` (required by HF Spaces Docker routing)
   - If running deterministic offline extractive mode (`$0`, zero external calls):
     - Variable: `RAG_OFFLINE` = `1`
     - Variable: `LLM_PROVIDER` = `none`
   - If enabling live Gemini answers inside the Space:
     - **Secret** (**New secret**): `GEMINI_API_KEY` = *(paste your Google AI Studio key)*
     - Variable: `LLM_PROVIDER` = `gemini`
     - Variable: `LLM_MODEL` = `gemini-3.5-flash-lite`
     - Variable: `RAG_OFFLINE` = `0`
5. Click **Factory rebuild** (if needed) under **Settings** and watch **Logs** until `Uvicorn running on http://0.0.0.0:7860` and `/health` returns `200 OK`.

### Option B: Render (Free Web Service — Docker Runtime, 512 MB RAM)

1. Sign in to **https://dashboard.render.com** and click **New +** -> **Web Service**.
2. Click **Build and deploy from a Git repository** -> Connect GitHub repo `Jee0512/findsrm` -> Click **Connect**.
3. Configure service settings:
   - **Language / Runtime:** **Docker**
   - **Branch:** `main`
   - **Instance Type:** **Free** ($0/month, 512 MB RAM — requires `requirements-ci.txt`, which `Dockerfile` uses by default!)
   - **Health Check Path:** `/health`
4. Expand **Advanced** -> **Environment Variables** -> **Add Environment Variable**:
   - `RAG_OFFLINE` = `1` (or `0` with secret `GEMINI_API_KEY`, `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`)
   - `RATE_LIMIT_MAX` = `20`
   - Note: Render automatically injects `PORT` (typically `10000`), and `Dockerfile`'s `CMD` binds `--port ${PORT:-8001}` cleanly.
5. Click **Create Web Service**. Render builds the Docker image and serves the HTTPS URL once `/health` passes.

---

## 4. Copyright & Licensing Check (Important Decision Before Making Public)

- **Raw PDFs (`data/raw_docs/*.pdf`):** Already excluded via `.gitignore` and `.dockerignore`. Never commit or publish institutional PDFs you do not own copyright to.
- **Extracted Markdown text (`data/docs/*.md`) & verbatim chunk prebuilt indexes:** Converting a copyrighted PDF into `.md` or storing full verbatim passage strings inside a prebuilt index still reproduces **SRMIST's underlying copyrighted text** verbatim (e.g., ~84 KB in `examination-policy.md`, ~40 KB in `mca_pg_regulations.md`). Standard OSS licenses like MIT apply to **your code**, NOT third-party institutional documents.
- **Plain recommendation — choose one before deploying publicly:**
  1. **Safest for public HF Space / public GitHub:** Remove `data/docs/*.md` from the public repo (keep only `data/sample_docs/` fixtures publicly), OR configure an opt-in startup bootstrap script that fetches official PDFs at runtime from SRMIST's own public `webstor.srmist.edu.in` URLs in `data/docs_manifest.csv` into ephemeral container storage (no redistribution of copyrighted text in your repo/image!).
  2. **Private Demo Space for Monday viva/review:** Deploy on HF Spaces with visibility set to **Private** (or run locally via Docker / `uvicorn --port 8001` during evaluation/demo) while checking with your MCA project guide/department whether publishing converted Markdown excerpts of public SRMIST circulars is permitted.

---

## 5. Local Docker Verification Commands

> **Status:** `docker build` / `docker run` **NOT YET RUN** locally (`Docker CLI 29.8.0` present, Docker Desktop daemon `dockerDesktopLinuxEngine` stopped). Start Docker Desktop, then run:

```powershell
docker build -t findsrm:local .
docker run -d --name findsrm-local -p 8001:8001 findsrm:local
Invoke-RestMethod http://127.0.0.1:8001/health
docker stop findsrm-local
docker rm findsrm-local
```

