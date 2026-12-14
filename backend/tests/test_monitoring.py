"""create_app skips Sentry under tests, so these run its init directly: a bad option crashes the server at startup."""

import sentry_sdk

from app.core.config import Settings
from app.main import init_sentry

DSN = "https://public@o0.ingest.sentry.io/0"  # well-formed but unused: no event is sent


def test_sentry_init_accepts_its_options_and_keeps_student_data_out():
    try:
        init_sentry(Settings(environment="development", sentry_dsn=DSN))
        client = sentry_sdk.get_client()
        assert client.is_active()
        assert client.options["max_request_body_size"] == "never"
        assert client.options["traces_sample_rate"] == 1.0
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.init()  # back to the no-op client for the rest of the suite


def test_sentry_samples_a_tenth_of_traces_in_production():
    try:
        init_sentry(Settings(environment="production", sentry_dsn=DSN))
        assert sentry_sdk.get_client().options["traces_sample_rate"] == 0.1
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.init()


def test_on_vercel_sentry_is_flushed_after_each_request_and_after_errors(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    flushed = []
    monkeypatch.setattr(sentry_sdk, "flush", lambda timeout=None: flushed.append(timeout))
    app = create_app()
    app.flush_sentry = True

    @app.get("/api/__boom")
    def boom():
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/api/meta/districts").status_code == 200
    assert client.get("/api/__boom").status_code == 500
    assert flushed == [2, 2]
