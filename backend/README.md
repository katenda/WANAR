# WANAR Practice — Backend

Django REST API for learner auth, guided learning, RAG chat, and document ingestion.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy the root `.env.example` to `../.env` and set `OPENAI_API_KEY`.

```bash
python manage.py migrate
python manage.py seed_learning_modules
python manage.py ingest_documents ../documents/
python manage.py runserver 8001
```

## Management commands

| Command | Purpose |
|---------|---------|
| `migrate` | Apply database migrations |
| `seed_learning_modules` | Create 11 learning modules with quiz data |
| `ingest_documents <path>` | Chunk PDFs, embed, and store in Chroma |
| `createsuperuser` | Create Django admin user (phone + password) |

### Ingest options

```bash
python manage.py ingest_documents ../documents/ --dry-run
python manage.py ingest_documents ../documents/ --force
```

## Apps

- **`accounts`** — `Learner` auth, learning modules, progress, quizzes
- **`rag`** — document ingestion, Chroma retrieval, chat, knowledge-base metadata

## Local files (gitignored)

- `db.sqlite3` — SQLite database
- `.venv/` — Python virtual environment
- `../chroma_data/` — Chroma vector store (at repo root)
- `../documents/*.pdf` — source PDFs (at repo root)

## Admin

http://127.0.0.1:8001/admin/ — log in with a superuser **phone** and password.
