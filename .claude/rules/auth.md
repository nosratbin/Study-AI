---
paths:
  - "backend/app/core/{security,deps,config}.py"
  - "backend/app/api/routes/auth.py"
  - "backend/app/services/{email,firebase,guest,verification}.py"
  - "backend/app/models/user.py"
  - "backend/tests/test_{auth,email_verification,google,guest}.py"
  - "web/src/lib/{api,auth,firebase,verification}.*"
  - "web/src/components/auth/**/*"
  - "web/src/app/**/{login,register,verify-email}/**/*"
  - "mobile/src/lib/{api,auth,google}.*"
  - "mobile/src/components/auth/**/*"
  - "mobile/src/app/**/{login,register,verify-email}.tsx"
---

# Auth and sessions

- **Auth model**: the backend issues its own JWTs (`app/core/security.py`).
  - Web gets them as httpOnly cookies `la_access` (path `/`) and `la_refresh` (path `/api/auth`).
  - Clients sending `X-Client-Type: mobile` get the tokens in the response body instead.
  - Google Sign-In: the client gets a Firebase ID token, `/api/auth/google` verifies it with google-auth (`app/services/firebase.py`), and the backend then issues its own JWT.
  - `users.token_version` revokes all of a user's sessions. Roles are always read from the DB, never from token claims.
  - Email verification (`services/verification.py`, `services/email.py`): `/register` returns `{email, resend_after}` and no session. One email carries a 6-digit code and a `/verify-email#token=` link (both stored as HMAC hashes). Unverified accounts can't log in (403 `email_unverified` sends a fresh code). Google sign-in counts as verified. Plus-aliases are rejected on both client and server. Mail goes via Resend's HTTPS API when `RESEND_API_KEY` is set (Railway below Pro blocks SMTP ports), else SMTP. Without either, dev logs the mail and tests read `email.OUTBOX`, while production returns 503. To send email after raising `ApiError`, pass `background=tasks`, because an endpoint's own tasks are dropped when it raises.
- **Own account**: `PATCH /auth/me` changes the name for any role; `POST /auth/password` needs the current password, bumps `token_version` and returns a new session, so every other device is signed out. Google-only accounts and guests have no password (`has_password` on the user). Forgotten password: `/auth/password/forgot` mails a `/reset-password#token=` link (an `email_verifications` row, same cooldown and expiry as sign-up; the same answer for every address), `/auth/password/reset` sets the password, ends every session and signs in.
- **Sessions**: tokens carry `jti` and `sid`. Logout writes both to `revoked_tokens` (`sid:<id>` keys); `is_revoked(db, payload)` checks both.
