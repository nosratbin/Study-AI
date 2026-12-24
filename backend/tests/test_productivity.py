"""To-do list and calendar (with Google Tasks), focus sessions, tracking board and scoreboard."""

import json
from datetime import UTC, datetime, timedelta

import httpx

from app.models import StudyTask
from app.models.enums import TaskStatus
from app.schemas.growth import dhaka_today
from app.services import google as g
from app.services import productivity as prod

from .test_billing import me
from .test_google import google  # noqa: F401  (fixture)
from .test_google import connected
from .test_guest import guest
from .test_phase4 import logout, student


def add(client, title="Revise loops", **kw):
    r = client.post("/api/planner/tasks", json={"title": title, "due_on": str(kw.pop("due_on", dhaka_today())), **kw})
    assert r.status_code == 201, r.text
    return r.json()


def test_calendar_tasks_have_times_and_month_ranges(client, db_session):
    student(client)
    t = add(client, start_time="16:30")
    assert t["start_time"] == "16:30:00" and not t["google_synced"]
    later = add(client, "Mock test", due_on=dhaka_today() + timedelta(days=30))
    start = dhaka_today().replace(day=1)
    end = start + timedelta(days=62)  # the longest range the API allows
    titles = [x["title"] for x in client.get(f"/api/planner/tasks?from={start}&to={end}").json()]
    assert titles[-1] == later["title"] and t["title"] in titles
    r = client.patch(f"/api/planner/tasks/{t['id']}", json={"start_time": "09:00"})
    assert r.json()["start_time"] == "09:00:00"


def test_tracking_board_counts_focus_tasks_and_streaks(client, db_session):
    student(client)
    u = me(db_session)
    now = datetime.now(UTC)
    for days_ago in (1, 2):  # done on the two previous days: a running streak
        db_session.add(StudyTask(user_id=u.id, title="Old", due_on=dhaka_today() - timedelta(days=days_ago), planned_minutes=30,
                                 status=TaskStatus.done, done_at=now - timedelta(days=days_ago)))
    db_session.commit()
    t = add(client)
    client.patch(f"/api/planner/tasks/{t['id']}", json={"status": "done"})
    s = client.post("/api/planner/sessions", json={"minutes": 25, "task_id": t["id"]})
    assert s.status_code == 201 and s.json()["task_title"] == "Revise loops"
    assert client.post("/api/planner/sessions", json={"minutes": 500}).status_code == 422  # one session is at most 4 hours

    b = client.get("/api/planner/tracking").json()
    assert len(b["days"]) == 30 and b["days"][-1]["day"] == str(dhaka_today())
    assert b["days"][-1] == {"day": str(dhaka_today()), "tasks_done": 1, "focus_minutes": 25, "lessons_completed": 0,
                             "assessments_taken": 0, "score": 10 + 5}
    assert b["current_streak"] == 3 and b["best_streak"] == 3
    assert b["sessions"][0]["minutes"] == 25


def test_scoreboard_ranks_everyone_with_capped_points_and_achievements(client, db_session):
    student(client)
    for i in range(15):  # only 10 finished tasks a day earn points
        t = add(client, f"Task {i}")
        client.patch(f"/api/planner/tasks/{t['id']}", json={"status": "done"})
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    t = add(client)
    client.patch(f"/api/planner/tasks/{t['id']}", json={"status": "done"})
    logout(client)
    hg, _ = guest(client, "student")  # guests never appear next to real students

    board = client.get("/api/planner/scoreboard", headers=hg).json()
    assert board["leaderboard"] == []
    student_login = client.post("/api/auth/login", json={"email": "rafi@example.com", "password": "secret123"})
    assert student_login.status_code == 200, student_login.text
    board = client.get("/api/planner/scoreboard").json()
    assert [(r["rank"], r["name"], r["score"], r["me"]) for r in board["leaderboard"]] == [
        (1, "Ayesha R.", 100, False), (2, "Rafi I.", 10, True)]
    assert board["my_score"] == 10 and board["my_rank"] == 2
    first = next(a for a in board["achievements"] if a["key"] == "first_task")
    assert first["earned"] and not next(a for a in board["achievements"] if a["key"] == "tasks_10")["earned"]
    assert any("Monday" in r for r in board["rules"])


def test_display_names_never_show_full_surnames():
    assert prod.display_name("Ayesha Siddika Rahman") == "Ayesha R."
    assert prod.display_name("Mim") == "Mim"
    assert prod.display_name("Md. Karim Hasan (sample)") == "Karim H." and prod.display_name("Md. Karim") == "Karim"


def test_tasks_sync_to_google_tasks(client, db_session, google, monkeypatch):  # noqa: F811
    lists, tasks = [], {}

    def fake_tasks(req: httpx.Request) -> httpx.Response:
        if not str(req.url).startswith(g.TASKS_API):
            return google(req)
        path = req.url.path
        if path.endswith("/users/@me/lists"):
            lists.append(json.loads(req.content)["title"])
            return httpx.Response(200, json={"id": "list-1"})
        tid = path.rsplit("/", 1)[-1]
        if req.method == "DELETE":
            tasks.pop(tid, None)
            return httpx.Response(204)
        body = json.loads(req.content)
        if req.method == "POST":
            tid = f"t{len(tasks) + 1}"
        elif tid not in tasks:
            return httpx.Response(404)
        tasks[tid] = body
        return httpx.Response(200, json={"id": tid})

    monkeypatch.setattr(g, "_client", lambda: httpx.Client(transport=httpx.MockTransport(fake_tasks)))
    connected(client, db_session, scopes=(g.FEATURE_SCOPES["tasks"],))
    assert client.get("/api/google/status").json()["features"]["tasks"]

    t = add(client, start_time="18:00", notes="Chapter 3")
    assert t["google_synced"] and lists == ["IccheGhuri"]
    assert tasks["t1"]["status"] == "needsAction" and "At 18:00" in tasks["t1"]["notes"]
    client.patch(f"/api/planner/tasks/{t['id']}", json={"status": "done"})
    assert tasks["t1"]["status"] == "completed"

    tasks.clear()  # the student deleted it in Google: the next change adds it back
    client.patch(f"/api/planner/tasks/{t['id']}", json={"title": "Revise loops again"})
    assert list(tasks.values())[0]["title"] == "Revise loops again"
    client.delete(f"/api/planner/tasks/{t['id']}")
    assert tasks == {}


def test_google_failure_never_blocks_the_planner(client, db_session, google, monkeypatch):  # noqa: F811
    monkeypatch.setattr(g, "_client", lambda: httpx.Client(transport=httpx.MockTransport(
        lambda req: google(req) if not str(req.url).startswith(g.TASKS_API) else httpx.Response(500))))
    connected(client, db_session, scopes=(g.FEATURE_SCOPES["tasks"],))
    t = add(client)
    assert not t["google_synced"]
