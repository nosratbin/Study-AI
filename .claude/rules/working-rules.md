# Working rules

## Rules and what enforces them

Each rule came from a repeated correction. Prefer making a mistake impossible over adding a line here; drop a row once its mistake can't happen.

| Rule | Enforced by |
|---|---|
| Dropdown panels never pin with `top-full`/`bottom-full`; use `dropSide()` + `DROP_CLASS` from `web/src/lib/drop-side.ts` | eslint `no-restricted-syntax` in `web/eslint.config.mjs` |
| Every `Settings` field is in `backend/.env.example` (11 older tuning defaults allowlisted, don't add more) | `backend/tests/test_deploy_drift.py` |
| Every `process.env.X` the web code reads is in `web/.env.example` | `web/src/lib/env-example.test.ts` |
| A name added to an `.env.example` is added to that app's `.env.local` too, with the code default or the real secret (`.env.local` overrides `.env`, so never put a value that differs from today's default) | same two tests, when `.env.local` exists (skipped in CI) |
| Deploys never migrate: run `alembic upgrade head` (and seed/rag for content) against the live DB yourself | `/api/health` reports `migrations: pending` and `status: degraded` |
| Startup-only code (Sentry init) runs in tests, not only in `create_app` | `backend/tests/test_monitoring.py` |
| New env vars also go to Vercel; tell the user which names | nothing (the user sets them); list the names in your reply |

## For unfamiliar features

For unfamiliar features, don't write from scratch - first search GitHub for open-source projects, compare approaches, then get started
