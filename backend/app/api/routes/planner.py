"""Study Planner: a to-do list and calendar (synced to Google Tasks), focus sessions, tracking board and scoreboard."""

import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Query, Response
from sqlalchemy import select

from app.core.config import get_settings
from app.core.deps import DbSession, StudentUser
from app.core.errors import ApiError
from app.models import Course, GoogleConnection, LearningProgress, Lesson, StudyTask, User, WorkSession
from app.models.enums import ProgressStatus, TaskStatus
from app.schemas.growth import (
    Achievement,
    DayRow,
    LeaderRow,
    PlannerSummary,
    ScoreboardOut,
    SessionIn,
    SessionOut,
    TaskIn,
    TaskOut,
    TaskSuggestion,
    TaskUpdate,
    TrackingOut,
    WeekTotals,
)
from app.services import google as g
from app.services import productivity as prod
from app.services.opportunities import aware

log = logging.getLogger("iccheghuri.planner")

router = APIRouter(prefix="/planner", tags=["study planner"])

DHAKA = timedelta(hours=6)
MAX_TASKS = 1000


def today() -> date:
    return (datetime.now(UTC) + DHAKA).date()  # Bangladesh calendar day


def task_out(db, t: StudyTask) -> TaskOut:
    lesson = db.get(Lesson, t.lesson_id) if t.lesson_id else None
    return TaskOut(id=str(t.id), title=t.title, due_on=t.due_on, planned_minutes=t.planned_minutes, status=t.status,
                   done_at=aware(t.done_at), lesson_id=str(t.lesson_id) if t.lesson_id else None,
                   lesson_title=lesson.title if lesson else None, notes=t.notes, start_time=t.start_time,
                   google_synced=bool(t.google_task_id))


def tasks_out(db, rows: Sequence[StudyTask]) -> list[TaskOut]:
    """`task_out` for a list. The lessons are read once and held, so each db.get finds its lesson in the session."""
    ids = {t.lesson_id for t in rows} - {None}
    held = db.scalars(select(Lesson).where(Lesson.id.in_(ids))).all() if ids else []
    out = [task_out(db, t) for t in rows]
    del held
    return out


def _google(db, user: User) -> g.GoogleApi | None:
    conn = db.query(GoogleConnection).filter_by(user_id=user.id).one_or_none()
    return g.GoogleApi(db, conn) if g.has_feature(conn, "tasks") and get_settings().google_enabled else None


def _sync(db, user: User, t: StudyTask) -> None:
    """Copy the task to the student's Google Tasks list. Best effort: the planner never fails because Google did."""
    if not (api := _google(db, user)):
        return
    url = f"{get_settings().web_app_url.rstrip('/')}/planner"
    body = g.task_body(title=t.title, due_on=t.due_on, done=t.status == TaskStatus.done, notes=t.notes,
                       start=t.start_time.strftime("%H:%M") if t.start_time else None, page_url=url)
    try:
        t.google_task_id = api.put_task(t.google_task_id, body)
        db.commit()
    except ApiError as e:
        db.rollback()
        log.warning("Google Tasks sync failed for task %s: %s", t.id, e.code)


def _own(db, user, task_id: uuid.UUID) -> StudyTask:
    t = db.get(StudyTask, task_id)
    if not t or t.user_id != user.id:
        raise ApiError(404, "task_not_found", "Task not found.")
    return t


def _check_due(d: date) -> None:
    if d < today() - timedelta(days=60) or d > today() + timedelta(days=366):
        raise ApiError(422, "validation_error", "Pick a date within the next year.", details=[{"field": "due_on", "message": "Pick a date within the next year."}])


@router.get("/tasks", response_model=list[TaskOut])
def tasks(user: StudentUser, db: DbSession, start: date | None = Query(default=None, alias="from"),
          end: date | None = Query(default=None, alias="to")):
    start = start or today() - timedelta(days=today().weekday())
    end = end or start + timedelta(days=6)
    if end < start or (end - start).days > 62:
        raise ApiError(422, "bad_range", "Choose a range of up to two months.")
    rows = db.scalars(select(StudyTask).where(StudyTask.user_id == user.id, StudyTask.due_on >= start, StudyTask.due_on <= end)
                      .order_by(StudyTask.due_on, StudyTask.created_at)).all()
    return tasks_out(db, rows)


@router.post("/tasks", response_model=TaskOut, status_code=201)
def add_task(body: TaskIn, user: StudentUser, db: DbSession):
    _check_due(body.due_on)
    if db.query(StudyTask).filter(StudyTask.user_id == user.id).count() >= MAX_TASKS:
        raise ApiError(409, "too_many_tasks", "Your planner is full. Delete some old tasks first.")
    if body.lesson_id:
        lesson = db.get(Lesson, body.lesson_id)
        if not lesson or not lesson.course.is_published:
            raise ApiError(404, "lesson_not_found", "Lesson not found.")
    t = StudyTask(user_id=user.id, **body.model_dump(), status=TaskStatus.todo)
    db.add(t)
    db.commit()
    _sync(db, user, t)
    return task_out(db, t)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: uuid.UUID, body: TaskUpdate, user: StudentUser, db: DbSession):
    t = _own(db, user, task_id)
    # null means "no change" for everything except notes (which it clears).
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None or k == "notes"}
    if changes.get("due_on"):
        _check_due(changes["due_on"])
    if "status" in changes and changes["status"] != t.status:
        t.done_at = datetime.now(UTC) if changes["status"] == TaskStatus.done else None
    for k, v in changes.items():
        setattr(t, k, v)
    db.commit()
    _sync(db, user, t)
    return task_out(db, t)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: uuid.UUID, user: StudentUser, db: DbSession):
    t = _own(db, user, task_id)
    if t.google_task_id and (api := _google(db, user)):
        try:
            api.delete_task(t.google_task_id)
        except ApiError as e:
            log.warning("Google Tasks delete failed for task %s: %s", t.id, e.code)
    db.delete(t)
    db.commit()
    return Response(status_code=204)


@router.post("/tasks/sync-google", response_model=list[TaskOut])
def sync_google(user: StudentUser, db: DbSession):
    """Copy upcoming tasks that aren't in Google Tasks yet (for example, ones made before connecting)."""
    if not _google(db, user):
        raise ApiError(409, "google_scope_missing", "Connect Google Tasks on the Google Workspace page first.")
    rows = db.scalars(select(StudyTask).where(StudyTask.user_id == user.id, StudyTask.google_task_id.is_(None),
                                              StudyTask.due_on >= today()).order_by(StudyTask.due_on).limit(50)).all()
    for t in rows:
        _sync(db, user, t)
    return tasks_out(db, rows)


# ---------- focus sessions ----------


def session_out(db, s: WorkSession) -> SessionOut:
    task = db.get(StudyTask, s.task_id) if s.task_id else None
    return SessionOut(id=str(s.id), started_at=aware(s.started_at), minutes=s.minutes, task_title=task.title if task else None)


@router.post("/sessions", response_model=SessionOut, status_code=201)
def add_session(body: SessionIn, user: StudentUser, db: DbSession):
    """Log a finished focus-timer session. It is dated by when it ended, minus its length."""
    if body.task_id:
        _own(db, user, body.task_id)
    s = WorkSession(user_id=user.id, task_id=body.task_id, minutes=body.minutes,
                    started_at=datetime.now(UTC) - timedelta(minutes=body.minutes))
    db.add(s)
    db.commit()
    return session_out(db, s)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: uuid.UUID, user: StudentUser, db: DbSession):
    s = db.get(WorkSession, session_id)
    if not s or s.user_id != user.id:
        raise ApiError(404, "session_not_found", "Session not found.")
    db.delete(s)
    db.commit()
    return Response(status_code=204)


# ---------- tracking board and scoreboard ----------


def _totals(a: prod.Activity, start: date) -> WeekTotals:
    days = [a.days[start + timedelta(days=i)] for i in range(7) if start + timedelta(days=i) in a.days]
    return WeekTotals(score=sum(d.score for d in days), tasks_done=sum(d.tasks_done for d in days),
                      focus_minutes=sum(d.focus_minutes for d in days), lessons_completed=sum(d.lessons_completed for d in days))


@router.get("/tracking", response_model=TrackingOut)
def tracking(user: StudentUser, db: DbSession):
    day0, recent, year = prod.build_all(db, user)
    current, best = prod.streaks(year, day0)
    days = []
    for i in range(29, -1, -1):
        d = day0 - timedelta(days=i)
        x = recent.days.get(d) or prod.Day()
        days.append(DayRow(day=d, tasks_done=x.tasks_done, focus_minutes=x.focus_minutes, lessons_completed=x.lessons_completed,
                           assessments_taken=x.assessments_taken, score=x.score))
    week = prod.week_start(day0)
    sessions = db.scalars(select(WorkSession).where(WorkSession.user_id == user.id).order_by(WorkSession.started_at.desc()).limit(10)).all()
    return TrackingOut(days=days, current_streak=current, best_streak=best, this_week=_totals(recent, week),
                       last_week=_totals(recent, week - timedelta(days=7)), sessions=[session_out(db, s) for s in sessions])


@router.get("/scoreboard", response_model=ScoreboardOut)
def scoreboard(user: StudentUser, db: DbSession):
    day0, recent, year = prod.build_all(db, user)
    week = prod.week_start(day0)
    ranked = prod.leaderboard(db, user, week)
    mine = prod.week_score(recent, week)
    my_rank = next((i + 1 for i, r in enumerate(ranked) if r[0] == user.id), None)
    rows = [LeaderRow(rank=i + 1, name=name, score=score, me=uid == user.id) for i, (uid, name, score) in enumerate(ranked[:prod.LEADERBOARD_SIZE])]
    life = prod.lifetime(db, user)
    life["best_streak"] = prod.streaks(year, day0)[1]
    achievements = [Achievement(key=k, title=t, description=d, earned=life[m] >= goal, progress=min(life[m], goal), goal=goal)
                    for k, t, d, m, goal in prod.ACHIEVEMENTS]
    rules = [f"{prod.TASK_POINTS} points per finished task (up to {prod.TASKS_PER_DAY} a day)",
             f"1 point per {prod.FOCUS_MINUTES_PER_POINT} minutes of focus (up to {prod.FOCUS_MINUTES_PER_DAY // 60} hours a day)",
             f"{prod.LESSON_POINTS} points per lesson completed", f"{prod.ASSESSMENT_POINTS} points per assessment taken",
             "Scores reset every Monday (Dhaka time)"]
    return ScoreboardOut(week_start=week, my_score=mine, my_rank=my_rank, leaderboard=rows, achievements=achievements,
                         lifetime=life, rules=rules)


@router.get("/suggestions", response_model=list[TaskSuggestion])
def suggestions(user: StudentUser, db: DbSession):
    """The next unfinished lesson in each course the student has started, not already planned."""
    progress = db.execute(select(LearningProgress.course_id, LearningProgress.lesson_id, LearningProgress.status)
                          .where(LearningProgress.user_id == user.id)).all()
    done = {lid for _, lid, st in progress if st == ProgressStatus.completed}
    started_courses = list(dict.fromkeys(cid for cid, _, _ in progress))
    planned = {lid for lid, in db.execute(select(StudyTask.lesson_id).where(
        StudyTask.user_id == user.id, StudyTask.status == TaskStatus.todo, StudyTask.lesson_id.is_not(None))).all()}
    out: list[TaskSuggestion] = []
    courses = db.scalars(select(Course).where(Course.id.in_(started_courses), Course.is_published.is_(True))).all() if started_courses else []
    if not courses and user.student_profile and user.student_profile.education_level:
        courses = db.scalars(select(Course).where(Course.is_published.is_(True), Course.level == user.student_profile.education_level)
                             .order_by(Course.order_index).limit(2)).all()
    for course in courses:
        nxt = next((l for l in course.lessons if l.id not in done), None)
        if nxt and nxt.id not in planned:
            out.append(TaskSuggestion(lesson_id=str(nxt.id), title=nxt.title, course_title=course.title, duration_min=nxt.duration_min))
    return out[:5]


@router.get("/summary", response_model=PlannerSummary)
def summary(user: StudentUser, db: DbSession):
    start = today() - timedelta(days=today().weekday())
    week = db.scalars(select(StudyTask).where(StudyTask.user_id == user.id, StudyTask.due_on >= start,
                                              StudyTask.due_on <= start + timedelta(days=6))).all()
    finished_days = {(aware(d) + DHAKA).date() for d, in db.execute(select(StudyTask.done_at).where(
        StudyTask.user_id == user.id, StudyTask.done_at.is_not(None),
        StudyTask.done_at >= datetime.now(UTC) - timedelta(days=120))).all()}
    streak, day = 0, today()
    if day not in finished_days:
        day -= timedelta(days=1)  # today isn't over yet: a streak through yesterday still counts
    while day in finished_days:
        streak, day = streak + 1, day - timedelta(days=1)
    return PlannerSummary(
        week_start=start, planned_minutes=sum(t.planned_minutes for t in week),
        done_minutes=sum(t.planned_minutes for t in week if t.status == TaskStatus.done),
        tasks_done=sum(t.status == TaskStatus.done for t in week), tasks_total=len(week), streak_days=streak,
    )
