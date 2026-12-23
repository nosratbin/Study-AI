from app.db import session

SUPABASE = "postgresql+psycopg://postgres.ref:p%40ss@aws-0-x.pooler.supabase.com:5432/postgres"


def _args(monkeypatch, url: str):
    """What _make_engine hands to create_engine: (parsed URL, keyword arguments)."""
    seen = {}
    real = session.create_engine
    monkeypatch.setattr(session, "create_engine", lambda u, **kw: seen.update(kw) or real(u, **kw))
    return session._make_engine(url).url, seen


def test_vercel_uses_the_transaction_pooler_with_a_small_pool(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    url, kw = _args(monkeypatch, SUPABASE)
    assert (url.port, url.password) == (6543, "p@ss")
    # Prepared statements break when the pooler moves a client between server connections.
    assert kw["connect_args"] == {"sslmode": "require", "prepare_threshold": None}
    assert kw["pool_size"] == 2
    assert _args(monkeypatch, "postgresql+psycopg://u:p@db.example.com:5432/app")[0].port == 5432


def test_elsewhere_the_database_url_is_used_as_given(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    url, kw = _args(monkeypatch, SUPABASE)
    assert url.port == 5432
    assert "pool_size" not in kw
