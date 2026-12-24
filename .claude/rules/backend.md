---
paths:
  - "backend/**/*"
---

# Backend

- **RBAC** lives in `app/core/deps.py` (`StudentUser`, `TeacherUser`, `AdminUser` annotated deps). Enforce permissions there, not in the UI. Self-registration only creates students.
- **Models**:
  - All tables live in `app/models/` (`user.py`, `learning.py`, `activity.py`) and use UUID PKs plus timestamp mixins.
  - Enums are `str_enum(...)`: VARCHAR plus a CHECK constraint, never native PG enums, so migrations stay portable between SQLite (tests) and Postgres (prod).
  - Supabase serves the `public` schema over REST, so every new table's migration must run `ALTER TABLE <name> ENABLE ROW LEVEL SECURITY` (Postgres only; no policies needed, FastAPI connects as the owner). `tests/test_deploy_drift.py` checks it.
  - Alembic uses the naming convention in `app/db/base.py`. Register new model modules in `app/models/__init__.py`.
- **PATCH routes** in billing and academies read the body with `patch_fields(body, Model)` (`app/db/base.py`): a null for a required column means "no change", for an optional one it clears it. Use it for new ones.
- **Encryption at rest**: `app/core/crypto.py` `seal`/`unseal` (Fernet, `DATA_ENCRYPTION_KEY`; production refuses to start without it). Use it for MindCare notes and support requests. Mood numbers stay plain.
- **Database connections on Vercel**: `app/db/session.py` moves the Supabase pooler from port 5432 to 6543 (transaction mode) when `VERCEL` is set, because session mode has only 15 slots for all instances. Run a script against the live DB with `VERCEL=1` to do the same.
- **Sample data**: `python -m app.seed_samples` adds made-up people (realistic names, never the word "sample", as the owner asked), payments, institutions and drafts for the staff portals (again = fresh dates, `--remove` = take it all out). `services/samples.py` holds the people, shared with guest mode. They use `SAMPLE_DOMAIN`, can't sign in, stay off the public scoreboard, but count in the admin numbers and revenue until removed. Never add MindCare data, audit rows or opportunities to it.
- **Teacher accounts** (`services/teachers.py`, `routes/teacher_applications.py`, web `/teach` and `/admin/teachers`): an application needs a work email, a staff page or an EIIN, and approving it needs a check of the job itself (a work email code alone isn't enough, students have such addresses too) plus a note. A staff invite from a verified institution turns a student account into an unverified teacher account only with `become_teacher: true`, adults only, and then counts as "vouched". Change roles with `set_role`, never `user.role = ...`: it resets verification and drops a membership that no longer fits. Every verified teacher sees all students' records (the owner decided not to limit it to their institution for now).
- **Staff routes**: filter people with `audience(viewer)` and courses with `visible_courses(viewer)` (another author's draft is a 404 for teachers). Admin reads are hidden from guest admins until allowlisted in `core/deps.py`. A new support request notifies admins without saying who or why. The contact form's inbox is `/admin/messages`.
