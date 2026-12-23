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
- **Encryption at rest**: `app/core/crypto.py` `seal`/`unseal` (Fernet, `DATA_ENCRYPTION_KEY`; production refuses to start without it). Use it for MindCare notes and support requests. Mood numbers stay plain.
