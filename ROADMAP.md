# WANAR Practice — Project Roadmap

RAG-powered study assistant for **Washington State Nursing Assistant Registered (NAR)** and related caregiver certification training, built on official DSHS curriculum documents.

---

## Project overview

| Item | Detail |
|------|--------|
| **Goal** | Answer study questions grounded in official WA training materials with citations |
| **Stack** | Django · SQLite · Chroma · React · Google Gemini |
| **Vector store** | Chroma (local `chroma_data/`) + SQLite for app/chunk text |
| **Source documents** | `documents/22-1830.pdf` (Fundamentals of Caregiving, 440 pp) · `documents/Mental health textbook .pdf` (116 pp) |
| **Expected corpus size** | ~500–900 chunks after ingestion |

---

## Architecture

```
documents/  →  ingest pipeline  →  Postgres (chunks + embeddings)
                                         ↑
User  →  React UI  →  Django API  →  retrieve top-K  →  Gemini LLM  →  answer + citations
```

### Components

| Layer | Technology | Responsibility |
|-------|------------|----------------|
| Frontend | React (Vite) | Chat UI, source citations, document filters |
| API | Django REST Framework | Chat, search, document management |
| Ingestion | Django management commands | PDF extract → chunk → embed → store |
| Embeddings | Gemini Embedding API | Vectorize chunks and queries |
| Generation | Gemini Flash | RAG answers from retrieved context |
| Database | PostgreSQL + pgvector | Users, sessions, documents, chunks, vectors |

---

## Phase 0 — Foundation

**Duration:** 1–2 days  
**Status:** Complete

### Tasks

- [x] Initialize Django project and app (`rag`)
- [x] Configure PostgreSQL with `pgvector` extension (Docker on port 5433)
- [x] Set up environment variables via `django-environ` (`.env` → `GEMINI_API_KEY`, `DATABASE_URL`)
- [x] Add `.gitignore` (`.env`, `__pycache__`, `node_modules`, `.venv`)
- [x] Scaffold React app (Vite + TypeScript)
- [x] Configure CORS between Django and React dev servers
- [x] Define initial database models:

```
Document   — title, filename, file_hash, page_count, ingested_at
Chunk      — document FK, content, page_start, page_end, section_title, embedding (vector)
ChatSession — optional, for history
ChatMessage — role, content, sources JSON
```

### Exit criteria

- Django and React run locally
- Postgres connects; pgvector extension enabled
- Migrations applied; admin accessible

---

## Phase 1 — Document ingestion

**Duration:** 2–4 days  
**Depends on:** Phase 0  
**Status:** Complete

### Tasks

- [x] Add PDF extraction (`pymupdf`) with per-page text
- [x] Clean extracted text (headers, footers, hyphenation, whitespace, NUL bytes)
- [x] Implement chunking (~1000 tokens, 150 overlap)
- [x] Attach metadata: `document`, `page_start`, `page_end`, `section_title`
- [x] Integrate Gemini Embeddings API (`gemini-embedding-001`, 768 dims) with batching and retries
- [x] Create management command: `python manage.py ingest_documents documents/`
- [x] Idempotent ingest: skip unchanged files via content hash (`--force` to override)
- [x] Ingest **Mental Health** PDF (114 chunks)
- [x] Ingest **Fundamentals of Caregiving** PDF (289 chunks)

### Exit criteria

- Both PDFs ingested with embeddings stored in pgvector
- Chunks visible in Django admin
- Re-running ingest does not duplicate data

---

## Phase 2 — Retrieval

**Duration:** 1–2 days  
**Depends on:** Phase 1  
**Status:** Complete (basic)

### Tasks

- [x] Build retrieval service: embed query → cosine similarity search
- [x] HNSW index on embedding column (from Phase 0 migration)
- [x] API endpoint: `GET /api/search/?q=...&top_k=5`
- [x] Optional document filter (`source_type=fundamentals` or `mental_health`)
- [x] Return chunks with score, page, section, and excerpt

### Manual test queries

| Question | Expected source |
|----------|-----------------|
| How long do NAR students have to become certified? | 120 days / 4 months |
| What is person-centered care? | Fundamentals curriculum |
| Signs of depression in elderly residents | Mental Health curriculum |

### Exit criteria

- Search returns relevant chunks with citations for test queries
- Similarity scores distinguish good vs weak matches

---

## Phase 3 — RAG generation

**Duration:** 2–3 days  
**Depends on:** Phase 2  
**Status:** Complete

### Tasks

- [x] Build RAG prompt template (context-only, cite sources, admit uncertainty)
- [x] API endpoint: `POST /api/chat/` with `{ "message": "...", "source_type": "all" }`
- [x] Pipeline: retrieve top-K → assemble context → Gemini `generateContent`
- [x] Response shape: `{ answer, sources, grounded, retrieved_count }`
- [x] Low-confidence guard: ungrounded response when no chunks pass min score
- [x] Token budget: truncate context (`RAG_MAX_CONTEXT_CHARS`)

### Prompt principles

- Answer **only** from provided context
- Cite document name and page when possible
- Say "I don't know" if context is insufficient
- Include study-aid disclaimer (not official DOH/DSHS advice)

### Exit criteria

- Chat endpoint returns grounded answers with source citations
- Hallucination spot-checks pass on evaluation questions

---

## Phase 4 — React frontend

**Duration:** 2–4 days  
**Depends on:** Phase 3  
**Status:** Complete (MVP)

### Tasks

- [x] Chat layout: message list, input, send button
- [x] Display assistant answers with expandable source citations
- [x] Loading and error states (API failures, rate limits)
- [x] Document filter toggles (Fundamentals / Mental Health / All)
- [ ] Optional: conversation history within session
- [x] Responsive layout for mobile study use

### Exit criteria

- End-to-end demo: user asks question → sees answer + sources in browser

---

## Phase 5 — Quality and evaluation

**Duration:** 3–5 days  
**Depends on:** Phase 4  
**Status:** Complete

### Tasks

- [x] Build evaluation set: 25 NAR study questions (`rag/data/eval_questions.json`)
- [x] Tune `RAG_MIN_SCORE` (0.58), hybrid fusion, keyword threshold
- [x] Log queries, retrieved chunks, and scores (`QueryLog` model + Django admin)
- [x] Add hybrid search (pgvector + Postgres full-text with RRF fusion)
- [x] Document known limitations and curriculum dates in UI

### Exit criteria

- [x] Evaluation set hits expected sources ≥80% of the time (**25/25 = 100%**)
- [x] Clear "I don't know" behavior on out-of-corpus questions (stricter grounding)

---

## Phase 6 — Production readiness

**Duration:** 1–2 weeks  
**Depends on:** Phase 5

### Tasks

- [ ] User authentication (students / instructors)
- [ ] Rate limiting on chat API
- [ ] Celery + Redis for async ingestion of new PDFs
- [ ] Docker Compose (Django, Postgres, React, optional Redis)
- [ ] CI: lint, tests, migration checks
- [ ] Ingest additional official sources:
  - WAC 246-841 / 246-841A (regulatory requirements)
  - DOH NAR application packets and FAQs
  - NNAAP candidate handbook (Pearson VUE)
- [ ] Deployment (Railway, Render, AWS, or similar)

### Exit criteria

- Deployed MVP with auth, monitoring, and documented runbook

---

## Future enhancements (post-MVP)

- [ ] Quiz / flashcard mode from retrieved chunks
- [ ] "Exam prep" vs "study" prompt modes
- [ ] Multi-language support (DSHS materials available in several languages)
- [ ] Instructor dashboard (popular questions, weak topics)
- [ ] Abstraction layer for vector store if corpus outgrows pgvector comfort zone

---

## Timeline summary

| Phase | Focus | Estimate |
|-------|-------|----------|
| 0 | Foundation | 1–2 days |
| 1 | Ingestion | 2–4 days |
| 2 | Retrieval | 1–2 days |
| 3 | RAG | 2–3 days |
| 4 | React UI | 2–4 days |
| 5 | Quality | 3–5 days |
| 6 | Production | 1–2 weeks |
| **MVP (Phases 0–4)** | **Working demo** | **~2–3 weeks** |
| **Full v1 (Phases 0–6)** | **Production-ready** | **~4–6 weeks** |

---

## Repository structure (target)

```
WANAR_practice/
├── backend/
│   ├── .venv/               # Python virtualenv
│   ├── config/              # Django settings
│   ├── rag/                 # models, ingestion, retrieval, chat API
│   ├── requirements.txt
│   ├── db.sqlite3
│   └── manage.py
├── chroma_data/             # Chroma vectors
├── frontend/                # React app
├── documents/               # Source PDFs
├── .env                     # Secrets (gitignored)
├── .gitignore
├── ROADMAP.md
└── README.md
```

---

## Environment variables

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Embeddings + LLM |
| `DATABASE_URL` | PostgreSQL connection string |
| `DJANGO_SECRET_KEY` | Django secret |
| `DJANGO_DEBUG` | `True` in dev only |
| `CORS_ALLOWED_ORIGINS` | React dev server URL |

---

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| PDF layout noise | pymupdf + page-level cleanup; inspect chunks early |
| Hallucination on exam facts | Strict context-only prompt + citations + low-confidence refusal |
| Missing regulatory content | Add DOH/WAC PDFs in Phase 6 |
| Outdated curriculum (2022–2024 PDFs) | Show document dates in UI; plan refresh pipeline |
| Gemini rate limits | Batch embeddings; exponential backoff; cache by chunk hash |
| API key exposure | `.gitignore`, never commit `.env`, use env vars in production |

---

## First sprint (recommended start)

1. Phase 0: Django + Postgres + pgvector + React scaffold
2. Phase 1: Ingest Mental Health PDF only
3. Phase 2–3: Search + chat API with Gemini
4. Phase 4: Minimal React chat page
5. Validate with 5 manual test questions before ingesting the 440-page Fundamentals doc

---

## Success metrics

| Metric | Target |
|--------|--------|
| Ingestion coverage | 100% of pages from both PDFs |
| Retrieval recall (eval set) | ≥80% hit expected document/page |
| Answer grounding | No unsourced factual claims on eval set |
| Response latency | <5 s for typical chat query |
| Citation accuracy | Page numbers match retrieved chunks |

---

*Last updated: June 2025*
