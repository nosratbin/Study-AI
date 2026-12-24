import os

# Must be set before app modules import settings.
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["FIREBASE_PROJECT_ID"] = ""
# Env vars beat .env/.env.local, so real developer keys never leak into tests. Tests opt in via fixtures.
for _key in ("GEMINI_API_KEY", "GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET", "GOOGLE_TOKEN_KEY", "DATA_ENCRYPTION_KEY",
             "SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM", "RESEND_API_KEY"):  # tests must never send real email
    os.environ[_key] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.fakes import FakeLLM


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def _get_db():
        yield db_session

    app.dependency_overrides[get_db] = _get_db
    limiter.reset()
    from app.services.email import OUTBOX

    OUTBOX.clear()
    FakeLLM.session = db_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_unverified(client, email="ayesha@example.com", password="secret123", name="Ayesha Rahman"):
    """Sign up only: the account exists but has no session until the email code is entered."""
    return client.post("/api/auth/register", json={"full_name": name, "email": email, "password": password})


def last_code(email: str) -> str:
    from app.services.email import OUTBOX

    mail = next(m for m in reversed(OUTBOX) if m.to == email.lower())
    return mail.subject.split(" ", 1)[0]


def register(client, email="ayesha@example.com", password="secret123", name="Ayesha Rahman", mobile=False):
    """Sign up and verify the email, like a student finishing registration. Returns the verify response (the session)."""
    r = register_unverified(client, email=email, password=password, name=name)
    if r.status_code != 201:
        return r
    headers = {"X-Client-Type": "mobile"} if mobile else {}
    return client.post("/api/auth/verify-email", json={"email": email, "code": last_code(email)}, headers=headers)


def same_institution(db, *people):
    """Put these (user, MemberRole) pairs in one verified institution."""
    from app.models import Institution, InstitutionMember
    from app.models.enums import InstitutionKind, InstitutionStatus

    inst = Institution(name="Padma College", kind=InstitutionKind.college, status=InstitutionStatus.verified)
    db.add(inst)
    db.flush()
    db.add_all([InstitutionMember(institution_id=inst.id, user_id=u.id, role=role) for u, role in people])
    db.commit()
    return inst


ONBOARDING = {
    "education_level": "college",
    "institution": "Dhaka College",
    "class_or_year": "HSC 2nd year",
    "district": "Dhaka",
    "birth_year": 2000,
    "preferred_language": "bn",
    "interests": ["Python", "AI", "python"],
}
