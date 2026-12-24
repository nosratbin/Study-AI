"""Tracking board and scoreboard: daily activity, streaks, focus sessions, weekly productivity score, achievements.

Built from planner tasks, focus sessions, lesson progress, assessment results and certificates only.
It never reads MindCare or support data (tests/test_phase4.py checks this module).
"""

import re
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AssessmentResult, Certificate, LearningProgress, StudyTask, User, WorkSession
from app.models.enums import ProgressStatus, Role, TaskStatus
from app.schemas.growth import dhaka_today
from app.services.guest import audience
from app.services.revenue import day_start, local_day
from app.services.samples import SAMPLE_DOMAIN

# Points. Daily caps stop farming: instant "done" tasks or a timer left running.
TASK_POINTS, TASKS_PER_DAY = 10, 10
FOCUS_MINUTES_PER_POINT, FOCUS_MINUTES_PER_DAY = 5, 480
LESSON_POINTS, ASSESSMENT_POINTS = 15, 10
LEADERBOARD_SIZE = 20


@dataclass
class Day:
    tasks_done: int = 0
    focus_minutes: int = 0
    lessons_completed: int = 0
    assessments_taken: int = 0

    @property
    def active(self) -> bool:
        return bool(self.tasks_done or self.focus_minutes or self.lessons_completed or self.assessments_taken)

    @property
    def score(self) -> int:
        return (min(self.tasks_done, TASKS_PER_DAY) * TASK_POINTS
                + min(self.focus_minutes, FOCUS_MINUTES_PER_DAY) // FOCUS_MINUTES_PER_POINT
                + self.lessons_completed * LESSON_POINTS + self.assessments_taken * ASSESSMENT_POINTS)


@dataclass
class Activity:
    days: dict[date, Day] = field(default_factory=lambda: defaultdict(Day))


def _utc(d: date) -> datetime:
    return day_start(d).astimezone(UTC)  # SQLite compares stored UTC text


def load(db: Session, user_ids: list[uuid.UUID] | None, since: date) -> dict[uuid.UUID, Activity]:
    """Per user, per Dhaka day since `since`. `user_ids=None` loads everyone (the leaderboard filters afterwards)."""
    out: dict[uuid.UUID, Activity] = defaultdict(Activity)
    t0 = _utc(since)

    def scope(q, col):
        return q.where(col.in_(user_ids)) if user_ids is not None else q

    for uid, at in db.execute(scope(select(StudyTask.user_id, StudyTask.done_at).where(
            StudyTask.status == TaskStatus.done, StudyTask.done_at >= t0), StudyTask.user_id)):
        out[uid].days[local_day(at)].tasks_done += 1
    for uid, at, minutes in db.execute(scope(select(WorkSession.user_id, WorkSession.started_at, WorkSession.minutes).where(
            WorkSession.started_at >= t0), WorkSession.user_id)):
        out[uid].days[local_day(at)].focus_minutes += minutes
    for uid, at in db.execute(scope(select(LearningProgress.user_id, LearningProgress.completed_at).where(
            LearningProgress.lesson_id.is_not(None), LearningProgress.status == ProgressStatus.completed,
            LearningProgress.completed_at >= t0), LearningProgress.user_id)):
        out[uid].days[local_day(at)].lessons_completed += 1
    for uid, at in db.execute(scope(select(AssessmentResult.user_id, AssessmentResult.completed_at).where(
            AssessmentResult.completed_at >= t0), AssessmentResult.user_id)):
        out[uid].days[local_day(at)].assessments_taken += 1
    return out


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def streaks(a: Activity, today: date) -> tuple[int, int]:
    """(current, best) runs of active days. Today still counts as open: a run through yesterday is current."""
    active = sorted(d for d, x in a.days.items() if x.active)
    best = run = 0
    prev = None
    for d in active:
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best, prev = max(best, run), d
    current, day = 0, today if today in a.days and a.days[today].active else today - timedelta(days=1)
    while day in a.days and a.days[day].active:
        current, day = current + 1, day - timedelta(days=1)
    return current, best


def week_score(a: Activity, start: date) -> int:
    return sum(a.days[start + timedelta(days=i)].score for i in range(7) if start + timedelta(days=i) in a.days)


def display_name(full_name: str) -> str:
    """First name and last initial: enough to recognise a classmate, not a full identity."""
    parts = re.sub(r"\s*\([^)]*\)$", "", full_name).split() or [full_name]  # "Mim Akter (sample)"
    return parts[0] if len(parts) < 2 else f"{parts[0]} {parts[-1][0]}."


def leaderboard(db: Session, viewer: User, start: date) -> list[tuple[uuid.UUID, str, int]]:
    """This week's scores for students in the viewer's world (guests never mix with real users, and sample students never
    compete with real ones), best first."""
    # shortcut: loads one week of rows for every student; move to a SQL GROUP BY when weekly activity passes ~100k rows.
    acts = load(db, None, start)
    users = {u.id: u for u in db.scalars(select(User).where(User.role == Role.student, User.is_active.is_(True), audience(viewer),
                                                           User.email.not_like(f"%@{SAMPLE_DOMAIN}"),
                                                           User.id.in_(list(acts))))} if acts else {}
    rows = [(uid, display_name(u.full_name), week_score(acts[uid], start)) for uid, u in users.items()]
    return sorted((r for r in rows if r[2] > 0), key=lambda r: (-r[2], r[1]))


ACHIEVEMENTS = [  # key, title, description, metric, goal
    ("first_task", "First step", "Finish your first planner task", "tasks", 1),
    ("tasks_10", "Getting things done", "Finish 10 tasks", "tasks", 10),
    ("tasks_50", "Task master", "Finish 50 tasks", "tasks", 50),
    ("streak_3", "Warming up", "Be active 3 days in a row", "best_streak", 3),
    ("streak_7", "One full week", "Be active 7 days in a row", "best_streak", 7),
    ("streak_30", "Unstoppable", "Be active 30 days in a row", "best_streak", 30),
    ("focus_5h", "Deep focus", "Log 5 hours of focus sessions", "focus_hours", 5),
    ("focus_25h", "Focus champion", "Log 25 hours of focus sessions", "focus_hours", 25),
    ("lessons_20", "Bookworm", "Complete 20 lessons", "lessons", 20),
    ("first_certificate", "Certified", "Earn your first course certificate", "certificates", 1),
]


def lifetime(db: Session, user: User) -> dict[str, int]:
    uid = user.id
    def count(model, *where) -> int:
        return db.scalar(select(func.count()).select_from(model).where(model.user_id == uid, *where)) or 0

    minutes = db.scalar(select(func.coalesce(func.sum(WorkSession.minutes), 0)).where(WorkSession.user_id == uid)) or 0
    return {
        "tasks": count(StudyTask, StudyTask.status == TaskStatus.done),
        "focus_hours": minutes // 60,
        "lessons": count(LearningProgress, LearningProgress.lesson_id.is_not(None), LearningProgress.status == ProgressStatus.completed),
        "certificates": count(Certificate),
    }


def tracking_since(today: date) -> date:
    return min(today - timedelta(days=29), week_start(today) - timedelta(days=7))


def build_all(db: Session, user: User) -> tuple[date, Activity, Activity]:
    """(today, last ~5 weeks of activity, full year of activity for streaks)."""
    today = dhaka_today()
    year = load(db, [user.id], today - timedelta(days=365))[user.id]
    recent = Activity(days=defaultdict(Day, {d: x for d, x in year.days.items() if d >= tracking_since(today)}))
    return today, recent, year
