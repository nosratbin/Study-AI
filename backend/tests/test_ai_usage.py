"""Daily caps on AI calls that store nothing. They must survive a server restart, which empties the in-memory limiter."""

import pytest

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.rate_limit import limiter
from app.models import AIDailyUse, User
from app.services import ai_usage

from .test_phase4 import student


@pytest.fixture()
def me(client, db_session) -> User:
    student(client)
    return db_session.query(User).one()


def spend(db, user, kind, times):
    for _ in range(times):
        ai_usage.count_use(db, user, kind)
        db.commit()


def test_the_cap_survives_a_restart_and_is_per_kind(db_session, me):
    limit = ai_usage.DAILY["quiz"][0]
    spend(db_session, me, "quiz", limit)
    limiter.reset()
    with pytest.raises(ApiError) as e:
        ai_usage.count_use(db_session, me, "quiz")
    assert e.value.status == 429 and e.value.code == "ai_daily_limit"
    db_session.rollback()
    assert db_session.query(AIDailyUse).one().uses == limit  # a refused call isn't counted
    spend(db_session, me, "coach", 1)


def test_a_new_day_starts_at_zero(db_session, me, monkeypatch):
    spend(db_session, me, "quiz", ai_usage.DAILY["quiz"][0])
    tomorrow = ai_usage.dhaka_today().replace(year=2099)
    monkeypatch.setattr(ai_usage, "dhaka_today", lambda: tomorrow)
    spend(db_session, me, "quiz", 1)


def test_guests_get_the_smaller_guest_cap(db_session, me):
    me.is_guest = True
    spend(db_session, me, "suggestions", get_settings().guest_ai_messages_per_day)
    with pytest.raises(ApiError):
        ai_usage.count_use(db_session, me, "suggestions")


def test_career_plans_are_capped(client, db_session, me):
    from app.main import app
    from app.seed_careers import seed_careers
    from app.services.llm import get_llm

    from .fakes import FakeLLM

    seed_careers(db_session)
    app.dependency_overrides[get_llm] = lambda: FakeLLM(quiz={"steps": [{"title": "Start", "detail": "Practise a little each day."}]})
    slug = client.get("/api/careers").json()[0]["slug"]
    assert client.post(f"/api/careers/{slug}/plan").status_code == 200
    spend(db_session, me, "suggestions", ai_usage.DAILY["suggestions"][0] - 1)
    r = client.post(f"/api/careers/{slug}/plan")
    assert r.status_code == 429 and r.json()["error"]["code"] == "ai_daily_limit"
