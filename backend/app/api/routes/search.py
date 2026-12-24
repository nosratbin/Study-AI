"""Quick search across what the signed-in person can open: published courses, their lessons and, for students, open opportunities."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import and_, func, or_, select

from app.core.deps import CurrentUser, DbSession
from app.models import Course, Lesson, Opportunity
from app.models.enums import Role
from app.services.opportunities import verified_query
from app.services.staff_dashboard import escape_like

router = APIRouter(prefix="/search", tags=["search"])

PER_KIND = 6


class SearchHit(BaseModel):
    kind: Literal["course", "lesson", "opportunity"]
    ref: str  # a course's slug, otherwise the id
    title: str
    note: str  # the course a lesson belongs to, the level of a course, the provider of an opportunity


@router.get("", response_model=list[SearchHit])
def search(user: CurrentUser, db: DbSession, q: str = Query(max_length=80)):
    words = q.split()[:6]
    if len("".join(words)) < 2:
        return []

    def has(*cols):
        """Every word, in any of these columns."""
        return and_(*(or_(*(c.ilike(f"%{escape_like(w)}%", escape="\\") for c in cols)) for w in words))

    def best(title):
        """Titles that hold the words come before matches elsewhere, then shorter titles."""
        return has(title).desc(), func.length(title), title

    hits = [SearchHit(kind="course", ref=c.slug, title=c.title, note=c.level.value.capitalize()) for c in db.scalars(
        select(Course).where(Course.is_published.is_(True), has(Course.title, Course.description)).order_by(*best(Course.title)).limit(PER_KIND))]
    hits += [SearchHit(kind="lesson", ref=str(i), title=t, note=course) for i, t, course in db.execute(
        select(Lesson.id, Lesson.title, Course.title).join(Course, Course.id == Lesson.course_id)
        .where(Course.is_published.is_(True), has(Lesson.title, Lesson.module)).order_by(*best(Lesson.title)).limit(PER_KIND))]
    if user.role == Role.student:
        hits += [SearchHit(kind="opportunity", ref=str(o.id), title=o.title, note=o.provider) for o in db.scalars(
            verified_query().where(or_(Opportunity.deadline.is_(None), Opportunity.deadline >= datetime.now(UTC)), has(Opportunity.title, Opportunity.provider))
            .order_by(*best(Opportunity.title)).limit(PER_KIND))]
    # The first hit is what Enter opens: a lesson named after the words beats a course that only mentions them.
    return sorted(hits, key=lambda h: not all(w.lower() in h.title.lower() for w in words))
