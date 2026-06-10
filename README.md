# WANAR Practice

RAG-powered study assistant for **Washington State NAR / caregiver certification** training. Learners work through official DSHS curriculum PDFs with a guided study path, AI tutor chat, quizzes, and downloadable books.

## Features

- **Knowledge base (RAG)** — semantic search over 500+ indexed sections from three DSHS books, with page citations
- **Learner profiles** — phone + password auth, token-based API access
- **Guided learning** — 11 modules across Fundamentals, Mental Health, and Dementia
- **Quizzes** — 3 multiple-choice questions per module with scoring
- **AI tutor chat** — context-aware answers grounded in curriculum; chat history per learner
- **Book library** — download official PDFs from the dashboard
- **Django admin** — manage learners, modules, and quiz attempts

## Stack

| Layer | Technology |
|-------|------------|
| Backend | Django 5 + Django REST Framework |
| App data | SQLite (`backend/db.sqlite3`) |
| Vectors | Chroma (`chroma_data/`) |
| Frontend | React 18 + TypeScript + Vite |
| LLM / embeddings | OpenAI (`gpt-4o-mini`, `text-embedding-3-small`) |

No Docker or Postgres required for local development.

## Prerequisites

- Python 3.11+ (3.14 tested)
- Node.js 18+
- [OpenAI API key](https://platform.openai.com/api-keys)

## Quick start

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd WANAR_practice
cp .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY`. Other values have sensible defaults for local dev.

### 2. Add curriculum PDFs

Place the three official DSHS PDFs in `documents/` (see [documents/README.md](documents/README.md)). Filenames must match what the ingest command expects.

### 3. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_learning_modules
python manage.py ingest_documents ../documents/
python manage.py runserver 8001
```

Health check: http://127.0.0.1:8001/api/health/

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173 (proxies `/api` to Django on port 8001)

### 5. First use

1. Open the app and **register** with your phone number and a password (4+ characters).
2. Complete the **3-step onboarding** to learn how the study path works.
3. Start a module, chat with the tutor, take the quiz, and mark lessons complete.

### 6. Admin (optional)

```bash
cd backend && source .venv/bin/activate
python manage.py createsuperuser
```

Log in at http://127.0.0.1:8001/admin/ using your **phone number** and password.

If you already registered that phone in the app, promote the account instead:

```bash
python manage.py shell
```

```python
from accounts.models import Learner
u = Learner.objects.get(phone="YOUR_PHONE")
u.is_staff = u.is_superuser = True
u.save()
```

## Project layout

```
WANAR_practice/
├── backend/           Django API, SQLite, management commands
├── frontend/          React dashboard (study path, chat, books, quizzes)
├── documents/         Source PDFs (not committed — add locally)
├── chroma_data/       Vector index (generated — not committed)
├── .env.example       Environment template
└── README.md
```

## API overview

| Endpoint | Description |
|----------|-------------|
| `GET /api/health/` | Service health |
| `GET /api/knowledge-base/` | Indexed books, topics, sample questions |
| `POST /api/auth/register/` | Create learner account |
| `POST /api/auth/login/` | Login (returns Bearer token) |
| `GET /api/auth/me/` | Current learner profile |
| `GET /api/learning/path/` | Study path with progress |
| `POST /api/learning/modules/{id}/start/` | Start a module |
| `GET /api/learning/modules/{id}/quiz/` | Module quiz questions |
| `POST /api/chat/` | Send message to AI tutor |
| `GET /api/chat/sessions/` | List chat history |
| `GET /api/documents/{id}/download/` | Download curriculum PDF |

Authenticated routes require header: `Authorization: Bearer <token>`

## Ingest & maintenance

```bash
cd backend && source .venv/bin/activate

# Preview what will be ingested
python manage.py ingest_documents ../documents/ --dry-run

# Re-ingest after PDF changes
python manage.py ingest_documents ../documents/ --force

# Re-seed learning modules (safe to re-run)
python manage.py seed_learning_modules
```

## Pushing to GitHub

This repo is set up so secrets and generated data stay local:

- `.env` — API keys (use `.env.example` as template)
- `documents/*.pdf` — copyrighted curriculum files
- `chroma_data/` — vector index (rebuild with ingest)
- `backend/db.sqlite3` — local database
- `.venv/`, `node_modules/`, `frontend/dist/`

```bash
git init
git add .
git status   # verify no .env, PDFs, or db.sqlite3 are staged
git commit -m "Initial commit: WANAR practice study assistant"
git branch -M main
git remote add origin https://github.com/YOUR_USER/WANAR_practice.git
git push -u origin main
```

After cloning on a new machine, repeat **Quick start** steps 2–4.

## Disclaimer

Study aid only. Always verify answers with official [DSHS](https://dshs.wa.gov/) and [Washington DOH](https://doh.wa.gov/) materials before exams or clinical decisions.
