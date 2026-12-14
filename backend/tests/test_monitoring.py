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
