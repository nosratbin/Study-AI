import os
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _make_engine(url: str):
    # hide_parameters: SQL errors in logs show placeholders, never bound values (emails, tokens, notes).
    kwargs: dict = {"pool_pre_ping": True, "hide_parameters": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        u = make_url(url)
        # Require TLS for any non-local database unless the URL says otherwise.
        if "sslmode" not in u.query and u.host not in ("localhost", "127.0.0.1", "::1"):
            kwargs["connect_args"] = {"sslmode": "require"}
        if os.environ.get("VERCEL"):
            # Every server instance keeps its own pool, and Supabase's session pooler (5432) has only 15 slots in
            # all. Port 6543 shares them per transaction; prepared statements don't survive that, so they're off.
            if (u.host or "").endswith(".pooler.supabase.com") and u.port == 5432:
                u = u.set(port=6543)
            kwargs["connect_args"] = {**kwargs.get("connect_args", {}), "prepare_threshold": None}
            kwargs |= {"pool_size": 2, "max_overflow": 8}
        url = u.render_as_string(hide_password=False)
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):  # SQLite ignores FKs unless asked
            dbapi_conn.execute("PRAGMA foreign_keys=ON")
    return engine


engine = _make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
