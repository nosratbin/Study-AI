"""Student Plus features: learning analytics, priority Project Lab reviews and advanced practice tests."""

import contextlib
import io
import re
from datetime import UTC, datetime

import pytest

from app.models import Assessment, Project, Role, SubscriptionPlan
from app.models.enums import AssessmentTier, ProjectStatus
from app.seed import seed_courses
from app.seed_academies import sync_plan_features
from app.seed_advanced import ADVANCED, seed_advanced
from app.seed_assessments import seed_assessments
from app.seed_plans import seed_plans

from .test_billing import buy, me
from .test_phase4 import logout, staff, student


@pytest.fixture()
def world(db_session):
    seed_plans(db_session)
    seed_courses(db_session)
    seed_assessments(db_session)
    seed_advanced(db_session)


def test_learning_analytics_need_plus_and_show_weak_topics(client, db_session, world):
    student(client)
    r = client.get("/api/students/analytics")
    assert r.status_code == 403 and r.json()["error"]["code"] == "plan_required"
    buy(client, "plus")

    course = client.get("/api/courses").json()[0]
    lesson = client.get(f"/api/courses/{course['slug']}").json()["lessons"][0]
    assert client.post("/api/learning/progress", json={"lesson_id": lesson["id"], "status": "completed"}).status_code in (200, 201)
    test = db_session.query(Assessment).filter_by(title="Python Basics").one()
    start = client.post(f"/api/assessments/{test.id}/start").json()
    wrong = {str(q.id): (q.correct_option + 1) % 4 for q in test.questions}
    assert client.post(f"/api/assessments/attempts/{start['attempt_id']}/submit", json={"answers": wrong}).status_code == 200

    a = client.get("/api/students/analytics").json()
    assert len(a["weeks"]) == 8
    this_week = a["weeks"][-1]
    assert this_week["lessons_completed"] == 1 and this_week["assessments_taken"] == 1
    assert a["topics"][0] == {"topic": "python", "correct": 0, "total": 8, "percent": 0}
    assert a["focus"] == ["python"]
    assert a["scores"][-1]["title"] == "Python Basics" and a["scores"][-1]["percent"] == 0
    row = next(c for c in a["courses"] if c["slug"] == course["slug"])
    assert row["lessons_done"] == 1 and 0 < row["percent"] <= 100


def test_plus_projects_are_reviewed_before_free_ones(client, db_session, world):
    student(client)
    free = me(db_session)
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    buy(client, "plus")
    plus = me(db_session, "rafi@example.com")
    db_session.add_all([
        Project(user_id=free.id, title="Free, older", status=ProjectStatus.submitted, submitted_at=datetime(2026, 1, 1, tzinfo=UTC)),
        Project(user_id=plus.id, title="Plus, newer", status=ProjectStatus.submitted, submitted_at=datetime.now(UTC)),
    ])
    db_session.commit()
    queue = client.get("/api/projects/review-queue", headers=staff(db_session, role=Role.teacher, email="t@example.com")).json()
    assert [(p["title"], p["priority_review"]) for p in queue] == [("Plus, newer", True), ("Free, older", False)]


def test_advanced_tests_are_seeded_and_open_with_plus(client, db_session, world):
    tests = db_session.query(Assessment).filter_by(tier=AssessmentTier.advanced, is_published=True).all()
    assert {t.title for t in tests} == {a["title"] for a in ADVANCED}
    assert all(len(t.questions) == 8 for t in tests)
    assert seed_advanced(db_session) == 0  # idempotent
    student(client)
    assert client.post(f"/api/assessments/{tests[0].id}/start").json()["error"]["code"] == "plan_required"
    buy(client, "plus")
    assert client.post(f"/api/assessments/{tests[0].id}/start").status_code == 200


def test_plus_features_are_no_longer_coming_soon(client, db_session):
    seed_plans(db_session)
    plus = db_session.query(SubscriptionPlan).filter_by(slug="plus").one()
    # A plan seeded before this release: flags missing and features still marked soon.
    plus.limits = {"ai_messages_per_day": 100}
    plus.features = [{"label": "Personalised learning analytics", "soon": True}, {"label": "Advanced assessments", "soon": True},
                     {"label": "Priority Project Lab reviews", "soon": True}]
    db_session.commit()
    sync_plan_features(db_session)
    db_session.commit()
    db_session.refresh(plus)
    assert not any(f["soon"] for f in plus.features)
    assert all(plus.limits[k] for k in ("advanced_assessments", "learning_analytics", "priority_reviews"))


def test_code_output_answers_are_right():
    """Every "What does this print?" answer in the advanced tests is checked by running its code."""
    checked = 0
    for a in ADVANCED:
        for prompt, options, correct, *_ in a["questions"]:
            m = re.search(r"```python\n(.*?)```", prompt, re.S)
            if not m or "print" not in prompt.split("```")[0]:
                continue
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(m.group(1), {})  # noqa: S102 - our own seed text
            assert out.getvalue().strip() == options[correct].strip(), prompt
            checked += 1
    assert checked >= 10
