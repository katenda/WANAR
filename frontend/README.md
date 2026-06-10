# WANAR Practice — Frontend

React + TypeScript dashboard for the WANAR study assistant.

## Setup

```bash
npm install
npm run dev
```

Runs at http://localhost:5173 and proxies `/api` to Django on port **8001** (see `vite.config.js`).

Start the backend first:

```bash
cd ../backend && source .venv/bin/activate && python manage.py runserver 8001
```

## Scripts

| Script | Purpose |
|--------|---------|
| `npm run dev` | Development server with hot reload |
| `npm run build` | Production build → `dist/` |
| `npm run preview` | Preview production build locally |

## Structure

```
src/
├── auth/           Login, register, AuthContext
├── learning/       StudyPath, QuizPanel, BookLibrary, ChatHistory, Onboarding
├── api.ts          API client (Bearer token)
├── App.tsx         Main dashboard layout
└── main.tsx        Entry point
```

## Local files (gitignored)

- `node_modules/`
- `dist/`
- `*.tsbuildinfo`
