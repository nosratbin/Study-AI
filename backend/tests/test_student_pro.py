"""Student Pro: AI learning coach, AI mock interviews and detailed project feedback. Practice help, never stored or scored."""

import pytest

from app.main import app
from app.models import Career
from app.seed import seed_courses
from app.seed_careers import seed_careers
from app.seed_plans import seed_plans
from app.services.llm import get_llm

from .fakes import FakeLLM
from .test_billing import buy
from .test_phase4 import DOC, student


@pytest.fixture()
def world(db_session):
    seed_plans(db_session)
    seed_courses(db_session)
    seed_careers(db_session)


def use(fake: FakeLLM) -> FakeLLM:
    app.dependency_overrides[get_llm] = lambda: fake
    return fake


def test_coach_needs_pro_and_only_links_lessons_we_offer(client, db_session, world):
    fake = use(FakeLLM(quiz={"summary": "Good steady start.", "goals": [
        {"title": "Finish the next lesson", "why": "Keeps momentum", "action": "Read it today", "item": "L1"},
        {"title": "Sign up elsewhere", "why": "-", "action": "-", "item": "https://example.com/scam"},
    ]}))
    student(client)
    course = client.get("/api/courses").json()[0]
    first = client.get(f"/api/courses/{course['slug']}").json()["lessons"][0]
    client.post("/api/learning/progress", json={"lesson_id": first["id"], "status": "completed"})
    assert client.post("/api/coach/plan").json()["error"]["code"] == "plan_required"
    buy(client, "plus")
    assert client.post("/api/coach/plan").status_code == 403  # Plus doesn't include the coach
    buy(client, "pro")

    r = client.post("/api/coach/plan")
    assert r.status_code == 200, r.text
    plan = r.json()
    assert plan["summary"] == "Good steady start." and "Not a grade" in plan["disclaimer"]
    assert plan["goals"][0]["link"].startswith("/lessons/") and plan["goals"][0]["link"] != f"/lessons/{first['id']}"
    assert plan["goals"][1]["link"] is None  # anything the model invents is dropped
    facts = fake.calls[-1]["turns"][0].content
    assert "L1 = " in facts and "mood" not in facts.lower()


def test_mock_interview_runs_five_questions_then_gives_feedback(client, db_session, world):
    career = db_session.query(Career).first()
    fake = use(FakeLLM(reply="Why do you want this role?", quiz={
        "overall": "Clear answers.", "strengths": ["Honest"], "improvements": ["Give examples"], "tips": ["Use STAR"]}))
    student(client)
    body = {"career_slug": career.slug, "turns": []}
    assert client.post("/api/coach/interview", json=body).json()["error"]["code"] == "plan_required"
    buy(client, "pro")

    turns: list[dict] = []
    for i in range(5):
        r = client.post("/api/coach/interview", json={"career_slug": career.slug, "turns": turns}).json()
        assert r["question"] == "Why do you want this role?" and r["questions_left"] == 5 - i and r["feedback"] is None
        turns += [{"role": "interviewer", "content": r["question"]}, {"role": "student", "content": f"Answer {i}"}]
    done = client.post("/api/coach/interview", json={"career_slug": career.slug, "turns": turns}).json()
    assert done["question"] is None and done["feedback"]["strengths"] == ["Honest"] and "not a score" in done["feedback"]["disclaimer"]
    assert "Never give a score" in fake.calls[-1]["system"]

    bad = client.post("/api/coach/interview", json={"career_slug": career.slug, "turns": [{"role": "student", "content": "hi"}]})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "bad_transcript"
    unanswered = client.post("/api/coach/interview", json={"career_slug": career.slug, "turns": turns[:1]})
    assert unanswered.json()["error"]["code"] == "answer_required"
    assert client.post("/api/coach/interview", json={"career_slug": "nope", "turns": []}).status_code == 404


def test_pro_gets_detailed_project_feedback(client, db_session, world):
    fake = use(FakeLLM(quiz={"strengths": ["Clear goal"], "improvements": ["Explain the loop"], "next_steps": ["Add hints"],
                             "criteria": [{"criterion": "Approach", "comment": "Good use of a loop."},
                                          {"criterion": "Made up", "comment": "Dropped."}]}))
    student(client)
    p = client.post("/api/projects", json={"title": "Quiz", "documentation": DOC}).json()
    basic = client.post(f"/api/projects/{p['id']}/ai-feedback").json()
    assert not basic["detailed"] and basic["criteria"] == [] and "criteria" not in fake.calls[-1]["json_schema"]["properties"]
    buy(client, "pro")
    r = client.post(f"/api/projects/{p['id']}/ai-feedback").json()
    assert r["detailed"] and r["criteria"] == [{"criterion": "Approach", "comment": "Good use of a loop."}]
    assert client.get(f"/api/projects/{p['id']}").json()["score"] is None
