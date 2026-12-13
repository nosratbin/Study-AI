"""Production refuses to start without the settings that keep sessions, cookies and MindCare data safe."""

import pytest
from cryptography.fernet import Fernet

from app.core.config import Settings

GOOD = {
    "environment": "production",
    "jwt_secret": "x" * 48,
    "database_url": "postgresql+psycopg://u:p@h/db",
    "cookie_secure": True,
    "data_encryption_key": Fernet.generate_key().decode(),
}


def test_good_production_settings_start():
    Settings(**GOOD).validate_runtime()


@pytest.mark.parametrize("change, message", [
    ({"jwt_secret": "short"}, "JWT_SECRET"),
    ({"jwt_secret": ""}, "JWT_SECRET"),
    ({"database_url": "sqlite:///x.db"}, "PostgreSQL"),
    ({"cookie_secure": False}, "COOKIE_SECURE"),
    ({"data_encryption_key": ""}, "DATA_ENCRYPTION_KEY"),
    ({"data_encryption_key": "not-a-key"}, "Fernet"),
])
def test_unsafe_production_settings_refuse_to_start(change, message):
    with pytest.raises(RuntimeError, match=message):
        Settings(**{**GOOD, **change}).validate_runtime()
