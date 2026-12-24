"""The mistake review deck (services/review.py) and quick search."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import Assessment, AssessmentQuestion, Course, Lesson, Opportunity, ReviewCard
from app.models.enums import AssessmentKind, EducationLevel, OpportunityCategory, VerificationStatus
from app.services import review
from tests.conftest import register
from tests.test_assessments import _by_title, _key, _setup


@pytest.fixture()
def today(monkeypatch):
    """A day the test can move forward."""
    clock = {"day": review.dhaka_today()}
    monkeypatch.setattr(review, "dhaka_today", lambda: clock["day"])
    return clock


def _take(client, db, title, wrong=0):
    """Take a test with the first `wrong` questions answered wrong. Returns (answer key, the ids answered wrong)."""
    a = _by_title(client, title)
    attempt = client.post(f"/api/assessments/{a['id']}/start").json()
    key, _ = _key(db, a["id"])
    missed = [q["id"] for q in attempt["questions"][:wrong]]
    answers = {qid: (opt + 1) % 4 if qid in missed else opt for qid, opt in key.items()}
    assert client.post(f"/api/assessments/attempts/{attempt['attempt_id']}/submit", json={"answers": answers}).status_code == 200
    return key, missed


def test_a_missed_question_comes_back_until_it_is_learned(client, db_session, today):
    _setup(client, db_session)
    key, (qid,) = _take(client, db_session, "Python Basics", wrong=1)
    assert client.get("/api/students/dashboard").json()["stats"]["review_due"] == 1
    r = client.get("/api/review")
    assert "correct_option" not in r.text and "explanation" not in r.text
    deck = r.json()
    assert (deck["due"], deck["learning"], deck["learned"], deck["next_due"]) == (1, 1, 0, None)
    assert deck["cards"][0]["question_id"] == qid and deck["cards"][0]["assessment_title"] == "Python Basics"

    for step, days in enumerate((1, 3, 7, 14), start=1):
        out = client.post(f"/api/review/{qid}/answer", json={"option": key[qid]}).json()
        assert out["is_correct"] and out["step"] == step and out["due_on"] == (today["day"] + timedelta(days=days)).isoformat()
        today["day"] += timedelta(days=days - 1)
        assert client.get("/api/review").json()["due"] == 0
        today["day"] += timedelta(days=1)
    assert client.post(f"/api/review/{qid}/answer", json={"option": key[qid]}).json()["due_on"] is None
    today["day"] += timedelta(days=400)
    deck = client.get("/api/review").json()
    assert (deck["due"], deck["learning"], deck["learned"], deck["cards"]) == (0, 0, 1, [])


def test_a_wrong_answer_starts_over_and_cannot_be_retried_the_same_day(client, db_session, today):
    _setup(client, db_session)
    key, (qid,) = _take(client, db_session, "Python Basics", wrong=1)
    client.post(f"/api/review/{qid}/answer", json={"option": key[qid]})
    today["day"] += timedelta(days=1)
    r = client.post(f"/api/review/{qid}/answer", json={"option": (key[qid] + 1) % 4})
    out = r.json()
    assert out["is_correct"] is False and out["step"] == 0 and out["explanation"] and "correct_option" not in r.text
    again = client.post(f"/api/review/{qid}/answer", json={"option": key[qid]})
    assert again.status_code == 404 and again.json()["error"]["code"] == "card_not_due"
    assert client.get("/api/review").json()["next_due"] == (today["day"] + timedelta(days=1)).isoformat()


def test_a_bad_option_is_refused_and_the_card_stays_due(client, db_session):
    _setup(client, db_session)
    _, (qid,) = _take(client, db_session, "Python Basics", wrong=1)
    assert client.post(f"/api/review/{qid}/answer", json={"option": 9}).status_code == 422
    assert client.get("/api/review").json()["due"] == 1


def test_decks_are_private(client, db_session):
    _setup(client, db_session)
    key, (qid,) = _take(client, db_session, "Python Basics", wrong=1)
    client.post("/api/auth/logout")
    register(client, email="other@example.com")
    assert client.get("/api/review").json()["cards"] == []
    assert client.post(f"/api/review/{qid}/answer", json={"option": key[qid]}).status_code == 404


def test_only_practice_tests_feed_the_deck(client, db_session):
    _setup(client, db_session)
    placement = next(a for a in client.get("/api/assessments").json() if a["is_placement"])
    _take(client, db_session, placement["title"], wrong=2)
    assert client.get("/api/review").json()["due"] == 0
    # A practice test that later becomes a final exam takes its questions out of the deck: exam answers aren't reviewed.
    _take(client, db_session, "Python Basics", wrong=2)
    assert client.get("/api/review").json()["due"] == 2
    db_session.scalar(select(Assessment).where(Assessment.title == "Python Basics")).kind = AssessmentKind.final_exam
    db_session.commit()
    assert client.get("/api/review").json()["due"] == 0


def test_the_first_visit_starts_from_the_latest_older_results(client, db_session):
    _setup(client, db_session)
    _take(client, db_session, "Python Basics", wrong=3)
    _take(client, db_session, "Python Basics", wrong=1)
    db_session.query(ReviewCard).delete()  # as if both were taken before the deck existed
    db_session.commit()
    assert client.get("/api/review").json()["due"] == 1


def test_missing_a_question_again_starts_it_over(client, db_session, today):
    _setup(client, db_session)
    key, (qid,) = _take(client, db_session, "Python Basics", wrong=1)
    client.post(f"/api/review/{qid}/answer", json={"option": key[qid]})
    _take(client, db_session, "Python Basics", wrong=1)
    db_session.expire_all()
    deck = client.get("/api/review").json()
    assert deck["due"] == 1 and deck["cards"][0]["step"] == 0
    assert db_session.query(ReviewCard).count() == 1
    assert db_session.get(AssessmentQuestion, uuid.UUID(qid)).correct_option == key[qid]


def test_search_finds_only_what_the_person_can_open(client, db_session):
    _setup(client, db_session)
    now = datetime.now(UTC)
    opp = {"description": "d", "category": OpportunityCategory.gov_scholarship, "provider": "Zeta Trust", "eligibility": "e", "official_url": "https://example.org"}
    draft = Course(title="Zeta draft", slug="zeta-draft", level=EducationLevel.school, is_published=False)
    live = Course(title="Zeta live", slug="zeta-live", description="Teaches wibbles", level=EducationLevel.school, is_published=True)
    db_session.add_all([draft, live])
    db_session.flush()
    db_session.add_all([
        Lesson(course_id=draft.id, title="Zeta hidden lesson"), Lesson(course_id=live.id, title="Zeta 100% lesson"),
        Lesson(course_id=live.id, title="Wibbles"),
        Opportunity(title="Zeta open", deadline=now + timedelta(days=5), verification_status=VerificationStatus.verified, **opp),
        Opportunity(title="Zeta closed", deadline=now - timedelta(days=5), verification_status=VerificationStatus.verified, **opp),
        Opportunity(title="Zeta unchecked", **opp),
    ])
    db_session.commit()
    find = lambda q: [h["title"] for h in client.get("/api/search", params={"q": q}).json()]  # noqa: E731
    assert find("zeta") == ["Zeta live", "Zeta 100% lesson", "Zeta open"]
    assert find("lesson ZETA") == ["Zeta 100% lesson"]
    assert find("wibbles") == ["Wibbles", "Zeta live"]  # a title match first, whatever its kind
    assert find("0%") == ["Zeta 100% lesson"] and find("z") == [] and find("%%") == []
    client.post("/api/auth/logout")
    assert client.get("/api/search", params={"q": "zeta"}).status_code == 401
    client.post("/api/auth/guest", json={"role": "teacher"})
    assert find("zeta") == ["Zeta live", "Zeta 100% lesson"]
