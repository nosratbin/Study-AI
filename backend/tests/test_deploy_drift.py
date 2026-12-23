"""Deploys never migrate and never copy env vars, so drift has to be visible: in /api/health and in .env.example."""

import re
from pathlib import Path

import pytest
from sqlalchemy import text

from app.api.routes.public import _migration_head
from app.core.config import Settings

# Tuning knobs with safe defaults that predate this check. Don't add to this list: put a new setting in .env.example.
UNLISTED_DEFAULTS = {"ACCESS_TOKEN_MINUTES", "AI_HISTORY_MESSAGES", "AI_TIMEOUT_SECONDS", "API_PREFIX", "APP_NAME", "EMBEDDING_DIM",
                     "GUEST_STUDENT_HOURS", "JWT_ALGORITHM", "RAG_TOP_K", "RATE_LIMIT_AUTH_PER_MINUTE", "REFRESH_TOKEN_DAYS"}


def test_every_setting_is_in_env_example():
    example = (Path(__file__).resolve().parents[1] / ".env.example").read_text(encoding="utf-8")
    listed = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", example, re.M))
    missing = sorted(f.upper() for f in Settings.model_fields if f.upper() not in listed | UNLISTED_DEFAULTS)
    assert not missing, f"Add these to backend/.env.example (and to Vercel, see docs/DEPLOYMENT.md): {missing}"


def test_health_reports_a_migration_the_live_database_is_missing(client, db_session):
    assert client.get("/api/health").json()["migrations"] == "untracked"  # test schema comes from create_all

    db_session.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
    db_session.execute(text("INSERT INTO alembic_version VALUES ('0001')"))
    db_session.commit()
    h = client.get("/api/health").json()
    assert (h["status"], h["migrations"]) == ("degraded", "pending")

    db_session.execute(text("UPDATE alembic_version SET version_num = :v"), {"v": _migration_head()})
    db_session.commit()
    h = client.get("/api/health").json()
    assert (h["status"], h["migrations"]) == ("ok", "current")


def test_env_local_lists_everything_in_env_example():
    """Local config must not lag the example: whoever adds a variable adds it to .env.local too (absent in CI)."""
    root = Path(__file__).resolve().parents[1]
    local = root / ".env.local"
    if not local.exists():
        pytest.skip("no backend/.env.local here (CI)")
    names = lambda p: set(re.findall(r"^\s*#?\s*([A-Z][A-Z0-9_]+)=", p.read_text(encoding="utf-8"), re.M))  # noqa: E731
    missing = sorted(names(root / ".env.example") - names(local))
    assert not missing, f"Add these to backend/.env.local (same value as the code default, or the real secret): {missing}"


def test_new_tables_enable_row_level_security():
    """Supabase serves the public schema over REST. 0018 locked every table that existed; later ones lock themselves."""
    versions = Path(__file__).parents[1] / "alembic" / "versions"
    for f in versions.glob("*.py"):
        text = f.read_text(encoding="utf-8")
        if f.name[:4] > "0018":
            assert text.count("op.create_table(") <= text.upper().count("ENABLE ROW LEVEL SECURITY"), f.name
