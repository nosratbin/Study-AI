# Commands

Backend (run from `backend/`, venv at `backend/.venv`):
```bash
.venv/Scripts/python -m pytest                                   # all API tests (in-memory SQLite)
.venv/Scripts/python -m pytest tests/test_auth.py::test_name     # single test
.venv/Scripts/uvicorn app.main:app --reload --port 8000          # dev server, docs at /api/docs
.venv/Scripts/alembic upgrade head                               # apply migrations to DATABASE_URL
.venv/Scripts/alembic revision --autogenerate -m "msg"           # new migration
DATABASE_URL="postgresql://u:p@h/x" .venv/Scripts/alembic upgrade head --sql   # check Postgres DDL offline
.venv/Scripts/python -m app.seed [--demo-users]                  # demo courses, assessments / accounts
.venv/Scripts/python -m app.services.rag                         # embed lessons into knowledge_chunks (needs GEMINI_API_KEY)
.venv/Scripts/python -m app.evals.tutor                          # tutor eval (EN/BN quality + safety) -> docs/evals/, uses live AI quotas
```

Web (run from `web/`, pnpm):
```bash
pnpm dev | pnpm build | pnpm lint | pnpm typecheck | pnpm test   # test = vitest run
pnpm vitest run src/lib/validation.test.ts -t "name"             # single test
```
`pnpm typecheck` runs `next typegen` first, so it works without a build. CI (`.github/workflows/ci.yml`) runs these same commands.
