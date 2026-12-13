"""Personalised learning analytics (Student Plus and Pro).

Built only from the student's own learning records: lesson progress, assessment results and AI Tutor usage.
It never reads MindCare or support data (tests/test_phase4.py checks this module).
"""

from collections import defaultdict
from datetime import UTC, date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AIConversation, AIMessage, Assessment, AssessmentResult, Course, LearningProgress, User
from app.models.enums import AssessmentKind, ChatRole, ProgressStatus
from app.schemas.growth import dhaka_today
from app.schemas.student import AnalyticsOut, CourseProgressRow, ScorePoint, TopicRow, WeekActivity
from app.services.assessment import pct
from app.services.revenue import day_start, local_day

WEEKS = 8
FOCUS_BELOW = 60  # a topic under this accuracy, with enough questions, is suggested as the next focus
MIN_QUESTIONS = 3


def build_analytics(db: Session, user: User) -> AnalyticsOut:
    today = dhaka_today()
    first_week = today - timedelta(days=today.weekday() + 7 * (WEEKS - 1))  # Monday, WEEKS weeks back
    since = day_start(first_week).astimezone(UTC)  # SQLite compares stored UTC text
    weeks = {first_week + timedelta(weeks=i): WeekActivity(week_start=first_week + timedelta(weeks=i)) for i in range(WEEKS)}

    def week_of(d: date) -> WeekActivity | None:
        return weeks.get(d - timedelta(days=d.weekday()))

    done = db.scalars(select(LearningProgress).where(LearningProgress.user_id == user.id, LearningProgress.lesson_id.is_not(None),
                                                     LearningProgress.status == ProgressStatus.completed)).all()
    for p in done:
        if p.completed_at and (w := week_of(local_day(p.completed_at))):
            w.lessons_completed += 1

    results = db.execute(select(AssessmentResult, Assessment).join(Assessment, Assessment.id == AssessmentResult.assessment_id)
                         .where(AssessmentResult.user_id == user.id, AssessmentResult.completed_at.is_not(None))
                         .order_by(AssessmentResult.completed_at)).all()
    topics: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    for r, a in results:
        if w := week_of(local_day(r.completed_at)):
            w.assessments_taken += 1
        if a.kind == AssessmentKind.final_exam:
            continue  # exams don't reveal per-topic answers to students
        for t, b in (r.topic_breakdown or {}).get("topics", {}).items():
            topics[t]["correct"] += b.get("correct", 0)
            topics[t]["total"] += b.get("total", 0)

    sent = db.scalars(select(AIMessage.created_at).join(AIConversation, AIConversation.id == AIMessage.conversation_id)
                      .where(AIConversation.user_id == user.id, AIMessage.role == ChatRole.user, AIMessage.created_at >= since)).all()
    for at in sent:
        if w := week_of(local_day(at)):
            w.ai_messages += 1

    rows = sorted((TopicRow(topic=t, correct=b["correct"], total=b["total"], percent=pct(b)) for t, b in topics.items() if b["total"]),
                  key=lambda r: (r.percent, r.topic))
    return AnalyticsOut(
        weeks=list(weeks.values()),
        topics=rows,
        focus=[r.topic for r in rows if r.percent < FOCUS_BELOW and r.total >= MIN_QUESTIONS][:3],
        scores=[ScorePoint(title=a.title, percent=round(100 * r.score / r.max_score) if r.max_score else 0, completed_at=r.completed_at)
                for r, a in results[-10:]],
        courses=_courses(db, user, done),
    )


def _courses(db: Session, user: User, done: list[LearningProgress]) -> list[CourseProgressRow]:
    by_course: dict = defaultdict(int)
    for p in done:
        by_course[p.course_id] += 1
    started = set(db.scalars(select(LearningProgress.course_id).where(LearningProgress.user_id == user.id)))
    out = []
    for c in db.scalars(select(Course).where(Course.id.in_(started))):
        total = len(c.lessons)
        if total:
            out.append(CourseProgressRow(slug=c.slug, title=c.title, lessons_done=by_course[c.id], lessons_total=total,
                                         percent=round(100 * by_course[c.id] / total)))
    return sorted(out, key=lambda r: (r.percent == 100, -r.percent, r.title))
