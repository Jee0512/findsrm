# FindSRM System Architecture

FindSRM is an offline-first, hybrid retrieval-augmented generation (RAG) assistant built over public SRMIST academic regulations, academic calendars, and examination ordinances.

---

## 1. End-to-End System Architecture

```mermaid
flowchart LR
  RawPDFs["SRMIST Public PDFs (gitignored raw_docs/)"] --> Ingest["src/add_docs.py &amp; src/ingest.py"]
  Ingest --> Docs["Clean Markdown + Front-Matter (data/docs/*.md)"]
  Docs --> Chunker["src/chunking.py (fixed / paragraph / sentence / heading)"]
  Chunker --> BM25["BM25 Index (src/retrieval.py)"]
  Chunker --> Dense["TF-IDF + SVD or MiniLM (src/retrieval.py)"]
  BM25 --> RRF["Reciprocal Rank Fusion (k=60)"]
  Dense --> RRF
  RRF --> Rerank["Heuristic or CrossEncoder Reranker (src/rerank.py)"]
  RRF --> Conflict["Conflict &amp; Freshness Checks (src/conflict.py)"]
  Rerank --> Gate{"Abstention &amp; Batch Gate (src/pipeline.py)"}
  Gate -- "coverage &lt; 0.50 or score &lt; 0.20" --> Abstain["Helpful Abstention + Office Routing"]
  Gate -- "batch ambiguous" --> BatchPrompt["Batch Selector Clarification"]
  Gate -- "passes" --> Guard["Prompt-Injection Filter (src/guard.py)"]
  Guard --> Gen["Offline Cited Extractive or Strict Gemini LLM (src/generate.py)"]
  Gen --> Cal["Calendar Enrichment (src/calendar_parser.py)"]
  Cal --> API["FastAPI Backend (app/api.py)"]
  Abstain --> API
  BatchPrompt --> API
  API --> SPA["Responsive Web SPA (static/index.html + static/app.js)"]
```

---

## 2. Ingestion & Table Extraction Data Flow

```mermaid
flowchart TD
  Manifest["data/docs_manifest.csv (Official URLs &amp; Topics)"] --> CLI["python -m src.add_docs"]
  LocalPDF["Local PDFs (data/raw_docs/*.pdf)"] --> CLI
  CLI --> Extract["pypdf Page-Tagged Text + Metadata Front-Matter"]
  Extract --> MdDocs["data/docs/*.md"]
  MdDocs --> StartupIndex["Startup Index Builder (src/ingest.py -> build_chunks)"]
  MdDocs --> TableExt["Structured Extractors (src/calendar_parser.py, src/table_extract.py)"]
  MdDocs --> GapCalc["Manifest Gap Checker (src/doc_gaps.py)"]
  StartupIndex --> MemoryVec["In-Memory BM25 + TF-IDF+SVD Matrices"]
  TableExt --> EvalFiles["results/table_extraction.json &amp; Live Calendar Cards"]
  GapCalc --> GapFiles["results/doc_gaps.json &amp; /api/gaps"]
```

---

## 3. Request Lifecycle Sequence (Streaming, Guardrails & Feedback)

```mermaid
sequenceDiagram
  autonumber
  actor Student
  participant UI as FindSRM Web SPA
  participant API as FastAPI + SlidingWindowRateLimiter
  participant Guard as Query Guard &amp; Sanitizer
  participant Pipe as RAG Pipeline
  participant Gen as Cited Extractive / Gemini Generator
  Student->>UI: Enter question (+ topic, batch, chatHistory)
  UI->>API: POST /ask/stream
  API->>API: Check per-IP rate limit (20 req/min)
  API->>Guard: check_user_question(question)
  alt Prompt-injection or override detected
    Guard-->>API: Reject (HTTP 400)
    API-->>UI: Error banner + Retry option
  else Valid question
    API->>Pipe: resolve_followup_query + rag.ask(...)
    Pipe->>Pipe: Hybrid RRF + Rerank + Batch &amp; Abstain Gate
    alt Coverage passes
      Pipe->>Guard: sanitize_document_text(chunks)
      Pipe->>Gen: Extract sentences or strict Gemini prompt
      Gen-->>API: Cited answer [n] + confidence + freshness + conflicts
    else Below threshold
      Pipe-->>API: Abstained + build_no_answer_help(...)
    end
    API-->>UI: SSE events (status -> token chunks -> done JSON)
    Student->>UI: Optional Thumbs Up/Down -> POST /feedback
  end
```

---

## 4. Deployment & Security Boundary Topology

```mermaid
flowchart LR
  User["Student Browser"] -->|HTTPS| Host["Docker Container (Non-root UID 1000)"]
  subgraph Container["Slim Python 3.11 Image (requirements-ci.txt)"]
    Uvicorn["Uvicorn + FastAPI (app/api.py)"]
    MdFiles["data/docs/*.md + results/*.json"]
    Health["/health Check + /privacy + Rate Limiter"]
  end
  Host --> Uvicorn
  Uvicorn -. "RAG_OFFLINE=0 + Host Secret GEMINI_API_KEY" .-> Gemini["Google Gemini API (gemini-3.5-flash-lite)"]
  Uvicorn -. "Blocked in git &amp; container (.gitignore / .dockerignore)" .- Secrets["Local .env &amp; Copyrighted PDFs (data/raw_docs/)"]
```

---

## 5. Core Module Responsibilities

| Module / Script | Role | Key Inputs / Outputs |
|---|---|---|
| `src/ingest.py` | Front-matter parser and metadata inferrer (`regulation_year`, `programme`) | `data/docs/*.md` -> `Chunk` list |
| `src/chunking.py` | 4 chunkers (`fixed`, `paragraph`, `sentence_window`, `heading_aware`) | Page-tagged text -> chunks |
| `src/retrieval.py` | `BM25`, `Dense` (TF-IDF + SVD), `MiniLMDense` (disk-cached), `rrf`, `coverage` | Query -> top-k candidates |
| `src/rerank.py` | Deterministic heuristic reranker + optional `CrossEncoder` | Candidates -> ordered top-k |
| `src/guard.py` | User query override detector & passage instruction sanitizer | Untrusted input/text -> safe text |
| `src/conflict.py` | Cross-chunk numeric discrepancy detector & stale-source warning (`180`d limit) | Top chunks -> `conflicts`, `freshness` |
| `src/calendar_parser.py` | Parses FSH Academic Calendar into structured semester milestone rows | Calendar query -> `calendar_events` |
| `src/table_extract.py` | Extracts tables from downloaded PDFs & scores cell accuracy on reference sample | `data/docs/*.md` -> `results/table_extraction.json` |
| `src/doc_gaps.py` | Compares `data/docs_manifest.csv` against indexed docs with zero PII | Manifest + feedback -> `/api/gaps` |
| `src/review_feedback.py` | Summarizes anonymized downvotes & exports evaluation candidates | `data/feedback.jsonl` -> `/api/feedback/summary` |
| `src/pipeline.py` | End-to-end orchestrator (`RAG.ask`, follow-up memory, no-answer routing) | User turn -> verified response dict |
| `app/api.py` | FastAPI endpoints (`/ask`, `/ask/stream`, `/feedback`, `/api/evaluation`, `/privacy`, `/health`) | HTTP requests -> SPA & telemetry |
