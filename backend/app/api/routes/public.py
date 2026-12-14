from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import text

from app.core.config import get_settings
from app.core.deps import DbSession
from app.core.rate_limit import rate_limit
from app.models import ContactMessage
from app.schemas.student import ContactIn
from app.services import edu_directory

router = APIRouter(tags=["public"])


@cache
def _migration_head() -> str | None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[3] / "alembic"))
    return ScriptDirectory.from_config(cfg).get_current_head()


def _migrations(db) -> str:
    """Deploys never migrate, so a release that needs a new table says so here instead of failing on first use."""
    try:
        applied = db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception:
        db.rollback()
        return "untracked"  # schema built without Alembic (tests)
    return "current" if applied == _migration_head() else "pending"


@router.get("/health")
def health(db: DbSession):
    s = get_settings()
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    migrations = _migrations(db) if db_ok else "unknown"
    return {
        "status": "ok" if db_ok and migrations != "pending" else "degraded",
        "database": "ok" if db_ok else "unreachable",
        "migrations": migrations,
        "database_engine": db.get_bind().dialect.name,
        "integrations": {"google_signin": s.firebase_enabled, "gemini": s.ai_enabled, "groq": bool(s.groq_api_key), "zai": bool(s.zai_api_key), "google_workspace": s.google_enabled, "email": s.email_enabled,
                         "sentry": bool(s.sentry_dsn), "guest_access": s.guest_access_enabled, "payments": s.payment_provider if s.payments_enabled else False, "payments_test_mode": s.payments_test_mode},
    }


@router.post("/contact", status_code=201, dependencies=[Depends(rate_limit("contact", 5, 600))])
def contact(body: ContactIn, db: DbSession):
    db.add(ContactMessage(**body.model_dump()))
    db.commit()
    return {"ok": True}


# Onboarding and settings suggestions. Public and cheap (in-memory lists), so the Expo app can use them before sign-in too.
@router.get("/meta/institutions", dependencies=[Depends(rate_limit("meta", 120, 60))])
def institutions(
    q: Annotated[str, Query(max_length=100)] = "",
    level: Literal["school", "college", "university"] | None = None,
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
):
    return {"items": edu_directory.search_institutions(q, level, limit)}


@router.get("/meta/districts")
def districts(response: Response):
    response.headers["Cache-Control"] = "public, max-age=86400"
    return {"items": edu_directory.districts()}
