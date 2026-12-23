# Deploying IccheGhuri to Vercel

Production runs on Vercel as one project with two services, defined in `vercel.json` at the repo root:

| Service | Root | Runs | Routes |
|---|---|---|---|
| web | `web/` | Next.js | everything except `/api/*` |
| backend | `backend/` | FastAPI (`app.main:app`), Python from `backend/.python-version` | `/api/*` |

Both services share one domain (https://iccheghuri.tech), so auth cookies stay first-party. Every push to `main` of `nosratbin/Study-AI` redeploys both.

`backend/Dockerfile` and `app/serve.py` are kept for a Railway or Docker host. Vercel doesn't use them.

## 1. Database: deploys never migrate or seed

Vercel builds never touch the database. After a change that adds a migration or seed content, run these locally against the live database (`backend/.env.local` points at it):

```bash
cd backend
.venv/Scripts/alembic upgrade head
.venv/Scripts/python -m app.seed
.venv/Scripts/python -m app.services.rag   # only when lesson content changed
```

## 2. Environment variables (Project → Settings → Environment Variables, Production)

| Variable | Value |
|---|---|
| `ENVIRONMENT` | `production`. Without it, the startup checks below are skipped and the API docs are public |
| `COOKIE_SECURE` | `true` |
| `DATABASE_URL` | Same as `backend/.env.local` (Supabase session pooler, port 5432). On Vercel the app switches to the transaction pooler (6543) itself, because session mode allows only 15 connections in total (`app/db/session.py`) |
| `JWT_SECRET` | New random value, 32+ characters (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `DATA_ENCRYPTION_KEY` | **Same** key as `backend/.env.local`. A different key makes existing MindCare notes and support requests unreadable |
| `GOOGLE_TOKEN_KEY` | Same as `backend/.env.local` (otherwise users must reconnect Google) |
| `GROQ_API_KEY`, `GEMINI_API_KEY`, `ZAI_API_KEY` | From `backend/.env.local` |
| `RESEND_API_KEY`, `SMTP_FROM` | Email sending. Production returns 503 on sign-up without one |
| `FIREBASE_PROJECT_ID` | From `backend/.env.local` |
| `GOOGLE_OAUTH_CLIENT_ID` / `GOOGLE_OAUTH_CLIENT_SECRET` | From `backend/.env.local` |
| `WEB_APP_URL` | `https://iccheghuri.tech` |
| `GOOGLE_OAUTH_REDIRECT_URI` | `https://iccheghuri.tech/api/google/callback` |
| `CORS_ORIGINS` | `["https://iccheghuri.tech"]` (JSON list, never `*`) |
| `GUEST_ACCESS_ENABLED` | `true` only while judges need one-click guest sign-in. The guest admin sees only guest data and aggregate figures |
| `PAYMENT_PROVIDER` | `test`. The only other value, `aamarpay`, is planned and turns checkout off for now. In test mode anyone can mark their own checkout paid, so test payments are not real revenue |
| `NEXT_PUBLIC_FIREBASE_*` | Every one of them, from `web/.env.local`. Set them before the build, because Next.js bakes them in |
| `SENTRY_DSN` | Backend error monitoring (Sentry project `iccheghuri-server`), from `backend/.env.local` |
| `NEXT_PUBLIC_SENTRY_DSN` | Web error monitoring (Sentry project `iccheghuri-web`), from `web/.env.local`. Set before the build |
| `SENTRY_AUTH_TOKEN` | Build only: uploads web source maps so production stack traces are readable. Sentry → Settings → Auth Tokens (org token). Never commit it |

Startup refuses to run in production with a short `JWT_SECRET`, a SQLite database, `COOKIE_SECURE=false` or a missing or invalid `DATA_ENCRYPTION_KEY` (`tests/test_config.py`).

## 3. Known limits on Vercel

- **Rate limits are per instance.** The login, coupon, checkout and AI-quiz limits are counted in memory, and Vercel runs several instances under load, so each limit can be exceeded several times over. Move the counters to Postgres or Redis before a public launch.
- **Real client IPs** come from `X-Forwarded-For`, which Vercel sets (`ProxyHeadersMiddleware` in `app/main.py`).

## 4. Custom domain

`iccheghuri.tech` is the primary domain and `www` redirects to it (308). In Cloudflare, both records must be **DNS only** (grey cloud), not proxied.

## 5. Google Cloud and Firebase

- [OAuth clients](https://console.cloud.google.com/auth/clients): open the web client.
  - Add `https://iccheghuri.tech` under **Authorized JavaScript origins**.
  - Add `https://iccheghuri.tech/api/google/callback` under **Authorized redirect URIs**.
- [Firebase console](https://console.firebase.google.com/): go to Authentication → Settings → **Authorized domains** and add `iccheghuri.tech`. Without this, Google Sign-In fails.
- [Audience](https://console.cloud.google.com/auth/audience): while the app is in Testing mode, add every judge's Google account as a test user (up to 100). Only test users can connect Drive and Calendar. Publishing may require Google verification, which is too slow for a competition.

## 6. Verify

- Open `https://iccheghuri.tech/api/health`. It should report `postgresql`, and `google_signin`, `gemini` and `google_workspace` should all be `true`.
- Then sign in, open a course, ask the AI Tutor a question, and connect Google at `/google`.

## Cost, timing, demo-day checklist

**Cost:** the Vercel Hobby plan is free for non-commercial use; a commercial launch needs Pro. Check https://vercel.com/pricing.

**Demo-day checklist** (the walkthrough itself is in `DEMO-SCRIPT.md`)
- **Supabase free tier** pauses inactive projects after about a week. Open the site the day before.
- **Gemini free tier** has per-minute limits. With many simultaneous users, some see "AI is busy". A paid key avoids this.
- **Production data:**
  - Demo accounts (`@demo.iccheghuri.local`) can only log in when `ENVIRONMENT` is not `production`, so they don't work on the live site. Create real staff accounts for the live site; an admin can then promote others on Admin → Users.
  - Verified MindCare support resources don't exist until you create them.
  - The database is shared with local development, so anything seeded locally also appears in production.

## Sources

- [Vercel services (vercel.json)](https://vercel.com/docs/project-configuration)
- [Supabase: connecting to Postgres (poolers)](https://supabase.com/docs/guides/database/connecting-to-postgres)
