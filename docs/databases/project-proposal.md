# Database Course Project Proposal

**Application:** WANAR Practice — Curriculum-Grounded Study Assistant for Caregiver / NAR Training  
**Stack:** React (web client) · Django REST API (server) · PostgreSQL (relational) · Chroma (vector store) · OpenAI embeddings + chat (RAG)

---

## 1. Team Roster

| Name | Role (draft) |
|------|----------------|
| *[Your name]* | *[e.g., Backend / DB / RAG]* |
| *[Teammate]* | *[e.g., Frontend]* |
| *[Teammate]* | *[e.g., Eval / Docs]* |
| *[Teammate]* | *[optional]* |

*(Replace with final roster before submission.)*

---

## 2. The Corpus

| Item | Detail |
|------|--------|
| **What it is** | Official Washington State DSHS caregiver training textbooks (PDF), plus derived text chunks and study-module metadata |
| **Sources (public curriculum materials)** | (1) *Fundamentals of Caregiving* (~440 pp), (2) *Mental Health Level 1* (~116 pp), (3) *Dementia Level 1* (~104 pp). Obtained from publicly distributed DSHS / training-program materials (no private patient or student records) |
| **How obtained** | Download public PDFs → ingest pipeline extracts text → chunk (~1000 tokens, overlap) → store text in relational DB and embeddings in Chroma |
| **Approximate row counts** | **3** documents · **~500–600** text chunks (currently **506**) · **11** learning modules · growing rows for learners, progress, chat sessions/messages, quiz attempts, query logs |

No non-public personal data or clinical records are used. Demo accounts are synthetic.

---

## 3. Question the Finished Application Answers Over That Corpus

**Primary question (over the corpus):**  
*Given a caregiver-trainee study question, which textbook passages (book + pages) support a correct answer, and what grounded answer should the tutor return?*

**Supporting questions the app also answers with stored data:**

- Which learning modules has this learner started/completed, and what were their quiz scores?
- Which past chat sessions/messages belong to this learner?
- Which documents are available to download, and what metadata (title, pages, chunk counts) describe them?

---

## 4. Users and Permissions

| User class | Who | May read | May write |
|------------|-----|----------|-----------|
| **Learner** | Caregiver trainees (phone + password accounts) | All curriculum documents/chunks (shared study corpus); own progress, quizzes, chat history | Own profile fields, module progress, quiz attempts, chat messages |
| **Instructor / Admin (staff)** | Course staff / demo admins | All curriculum metadata; all learner progress and quiz aggregates (for oversight) | Learning modules, document ingest metadata; promote/manage accounts via admin |
| **Anonymous** | Not logged in | Health/status only (no corpus Q&A, no downloads) | Register / login only |

**Permission rule (draft):** Curriculum content is readable by any authenticated learner (shared public training corpus). Private learner artifacts (chat, progress, quiz answers) are readable only by the owning learner (and staff). Learners cannot read other learners’ sessions.

---

## 5. First-Draft Entity-Relationship Sketch

```
Learner 1──1 LearnerToken
Learner *──1 LearningModule          (active_module, optional)
Learner *──* LearningModule          via LearnerModuleProgress
Learner 1──* QuizAttempt ──* LearningModule
Learner 1──* ChatSession 1──* ChatMessage
Learner 1──* QueryLog

Document 1──* Chunk
Chunk  ≈→  Chroma embedding (vector store; id = document_id_chunk_index)

LearningModule (order, title, source_type, objectives JSON, quiz_questions JSON)
Document (title, filename, source_type, page_count, file_hash, ingested_at)
Chunk (content, page_start, page_max/end, section_title, chunk_index, token_count)
```

**Cardinality notes (draft, revisable):** One document has many chunks; one learner has many sessions; progress is a unique (learner, module) pair; quiz attempts are historical many-to-one to modules.

---

## Additional Design Notes (Assignment Prompts)

### Problem domain
Adult vocational study support: trainees need answers grounded in official curriculum with citations, plus tracked study progress—not generic ungrounded chatbot replies.

### Relational data (PostgreSQL / Django ORM)
User accounts & auth tokens; document/chunk **metadata and text**; learning modules; progress; quiz attempts; chat sessions/messages; query/latency logs. PostgreSQL is the system of record for users, permissions, and structured learning analytics.

### Vector / document stores
- **Vector:** Chroma stores embeddings for semantic retrieval over chunks (`text-embedding-3-small`, ~768-d).  
- **Document-ish:** PDF files on disk; chunk text also in relational `Chunk` rows for joins/filters by `source_type` and page.  
- **Graph store:** Not required for v1; optional later (e.g., module → related sections graph). Dataset = public curriculum PDFs above; eval questions generated/curated by the team (`eval_questions.json`), not scraped private data.

### RAG / inference plan
1. Embed query → retrieve top-k similar chunks (optional score threshold / book filter).  
2. Build grounded prompt with citations → generate with OpenAI chat model (e.g., `gpt-4o-mini`).  
3. Return answer + sources; log latency/retrieval stats.  
**Environment:** Local full stack (Django on localhost, React/Vite, PostgreSQL, local Chroma). Models used via OpenAI API (no training of foundation models required). Optional semester evolution: hybrid keyword+vector retrieval, budget-aware `top_k`, stronger eval harness.

### Scope for semester demo
Login → ask curriculum question → see cited answer → view study path/quiz → download book metadata. Accomplishable because a working prototype already exists; coursework will refine schema, permissions clarity, and evaluation.
