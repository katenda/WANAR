# Database Course Project Proposal

**Application:** WANAR Practice — Curriculum-Grounded Study Assistant for Caregiver / NAR Training  
**Stack:** React (web client) · Django REST API (server) · PostgreSQL + pgvector (relational + vector) · OpenAI embeddings + chat (RAG)

---

## 1. Team Roster

| Name | Student Number | Role |
|------|----------------|------|
| Enock Katenda | 800775240 | Full stack (client, server, database, RAG) |

Solo project submission.

---

## 2. The Corpus / Dataset

**Dataset name:** Washington State DSHS Caregiver Training Curriculum (PDF textbooks) + derived text chunks

| Item | Detail |
|------|--------|
| **What it is** | Public caregiver / NAR training textbooks (PDF), plus derived text chunks and study-module metadata produced by an ingest pipeline |
| **Where it comes from** | Publicly distributed Washington State DSHS caregiver training materials (official curriculum). No private patient records, grades, or personal clinical data |
| **Source documents** | (1) *Fundamentals of Caregiving*, 3rd Ed. (~440 pp) · (2) *Mental Health Level 1* (~116 pp) · (3) *Dementia Level 1* (~104 pp) |
| **How it will be obtained** | Obtain public curriculum PDFs → extract text → chunk (~1000 tokens with overlap) → store chunk text, page metadata, **and embeddings** in PostgreSQL (pgvector) |
| **Approximate row counts** | **3** documents · **~500–600** text chunks (currently **506**: ~289 fundamentals, ~114 mental health, ~103 dementia) · **11** learning modules · plus growing rows for learners, progress, chat sessions/messages, quiz attempts, and query logs |

**One-line summary:** Public DSHS caregiver training PDFs (~660 pages total) ingested into ~500–600 page-indexed text chunks in PostgreSQL for both relational queries and vector similarity search.

---

## 3. Question the Finished Application Answers Over That Corpus

**Primary question:**  
*Given a caregiver-trainee study question, which textbook passages (book + pages) support a correct answer, and what grounded answer should the tutor return?*

**Supporting questions answered from stored data:**

- Which learning modules has this learner started/completed, and what were their quiz scores?
- Which past chat sessions/messages belong to this learner?
- Which documents are available, and what metadata (title, pages, chunk counts) describe them?

---

## 4. Users and Permissions

| User class | Who | May read | May write |
|------------|-----|----------|-----------|
| **Learner** | Caregiver trainees (phone + password accounts) | All curriculum documents/chunks (shared study corpus); own progress, quizzes, chat history | Own profile fields, module progress, quiz attempts, chat messages |
| **Instructor / Admin (staff)** | Course staff / demo admins | All curriculum metadata; learner progress and quiz aggregates | Learning modules, document ingest metadata; manage accounts via admin |
| **Anonymous** | Not logged in | Health/status only (no corpus Q&A, no downloads) | Register / login only |

**Permission rule (draft):** Curriculum content is readable by any authenticated learner (shared public training corpus). Private learner artifacts (chat, progress, quiz answers) are readable only by the owning learner (and staff). Learners cannot read other learners’ sessions. Demo accounts are synthetic.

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
Chunk.embedding : vector(768)        (pgvector; cosine / L2 similarity)

LearningModule (order, title, source_type, objectives JSON, quiz_questions JSON)
Document (title, filename, source_type, page_count, file_hash, ingested_at)
Chunk (content, page_start, page_end, section_title, chunk_index, token_count, embedding)
```

**Cardinality notes (draft, revisable):** One document has many chunks; each chunk row holds text **and** its embedding in PostgreSQL; progress is a unique (learner, module) pair; quiz attempts are historical many-to-one to modules.

---

## Additional Design Notes

### Problem domain
Adult vocational study support: trainees need answers grounded in official curriculum with citations, plus tracked study progress—not generic ungrounded chatbot replies.

### Relational data (PostgreSQL / Django ORM)
User accounts & auth tokens; document/chunk **metadata and text**; learning modules; progress; quiz attempts; chat sessions/messages; query/latency logs. PostgreSQL is the system of record for users, permissions, and structured learning analytics (local or Docker-hosted for development).

### Vector / document stores
- **Vector (in PostgreSQL):** Enable the **pgvector** extension; store each chunk embedding as `vector(768)` (OpenAI `text-embedding-3-small`) on the `Chunk` table (or a 1:1 embedding table). Similarity search via SQL (`ORDER BY embedding <=> query_vector LIMIT k`), optionally filtered by `source_type` / page in the same query.  
- **Document:** PDF files on disk; chunk text remains in relational `Chunk` rows for joins and filters.  
- **Graph (in PostgreSQL):** Concept and curriculum graph stored as node/edge tables (or recursive relationships). Edges include chunk `MENTIONS` concept, module `COVERS` concept, module `PREREQUISITE` module, and concept `RELATED_TO` concept across books. Queries use recursive CTEs (multi-hop expansion, prerequisite paths). See `graph-extension-plan.md`. Dataset = the same public curriculum PDFs; concepts are extracted from those chunks (no private data).

### RAG / inference plan
1. Embed query → retrieve top-k similar chunks from PostgreSQL/pgvector (optional score threshold / book filter in SQL).  
2. Build grounded prompt with citations → generate with OpenAI chat model (e.g., `gpt-4o-mini`).  
3. Return answer + sources; log latency/retrieval stats.  
**Environment:** Local full stack (Django, React/Vite, PostgreSQL + pgvector). Models via OpenAI API (no foundation-model training required). Optional later: hybrid keyword+vector retrieval (SQL + `tsvector` / trigram) and stronger evaluation.

### Scope for semester demo
Login → ask a curriculum question → see a cited answer → view study path/quiz → inspect document metadata. Scope is accomplishable with a working prototype already in progress; coursework will migrate vector search into PostgreSQL/pgvector and refine schema, permissions, and evaluation.
