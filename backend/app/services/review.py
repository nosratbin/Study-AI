"""Mistake review: practice-test questions a student got wrong come back after 1, 3, 7 and 14 days (a Leitner box) until they
have been answered right five times in a row.

Placement tests stay out, because they measure a level, and so do final exams, whose answers are never reviewed. Answers here
are marked against the stored key, which never leaves the server, and earn no score.
"""

import uuid
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Assessment, AssessmentQuestion, AssessmentResult, ReviewCard
from app.models.enums import AssessmentKind
from app.schemas.growth import dhaka_today

INTERVALS = (1, 3, 7, 14)  # days until the next look after the 1st, 2nd, 3rd and 4th right answer; the 5th means learned
_REVIEWED = (Assessment.kind == AssessmentKind.practice, Assessment.is_placement.is_(False), Assessment.is_published.is_(True))


def add_mistakes(db: Session, a: Assessment, r: AssessmentResult) -> int:
    """Put this result's wrong and skipped questions in the deck, due today. One already there starts over. The caller commits."""
    if a.kind != AssessmentKind.practice or a.is_placement or not r.answers:  # nothing answered: the time just ran out
        return 0
    wrong = [q.id for q in a.questions if r.answers.get(str(q.id)) != q.correct_option]
    if wrong:
        today = dhaka_today()
        insert = (postgresql if db.get_bind().dialect.name == "postgresql" else sqlite).insert
        stmt = insert(ReviewCard).values([{"user_id": r.user_id, "question_id": qid, "step": 0, "due_on": today} for qid in wrong])
        db.execute(stmt.on_conflict_do_update(index_elements=["user_id", "question_id"], set_={"step": 0, "due_on": today, "updated_at": func.now()}))
    return len(wrong)


def backfill(db: Session, user_id: uuid.UUID) -> None:
    """First visit with an empty deck: start it from the latest result of each test taken before the deck existed."""
    if db.scalar(select(ReviewCard.question_id).where(ReviewCard.user_id == user_id).limit(1)):
        return
    seen: set[uuid.UUID] = set()
    rows = db.execute(select(AssessmentResult, Assessment).join(Assessment, Assessment.id == AssessmentResult.assessment_id)
                      .options(selectinload(Assessment.questions))
                      .where(AssessmentResult.user_id == user_id, AssessmentResult.completed_at.is_not(None), *_REVIEWED)
                      .order_by(AssessmentResult.completed_at.desc())).all()
    for r, a in rows:
        if a.id not in seen:
            seen.add(a.id)
            add_mistakes(db, a, r)
    db.commit()


def _cards(user_id: uuid.UUID, *cols):
    return (select(*cols).select_from(ReviewCard).join(AssessmentQuestion, AssessmentQuestion.id == ReviewCard.question_id)
            .join(Assessment, Assessment.id == AssessmentQuestion.assessment_id).where(ReviewCard.user_id == user_id, *_REVIEWED))


def due_count(db: Session, user_id: uuid.UUID) -> int:
    return db.scalar(_cards(user_id, func.count()).where(ReviewCard.due_on <= dhaka_today())) or 0


def deck(db: Session, user_id: uuid.UUID, limit: int) -> tuple[list[tuple[ReviewCard, AssessmentQuestion]], dict]:
    """The questions due today, longest wait first, and how the whole deck stands."""
    due = db.execute(_cards(user_id, ReviewCard, AssessmentQuestion).options(joinedload(AssessmentQuestion.assessment))
                     .where(ReviewCard.due_on <= dhaka_today())
                     .order_by(ReviewCard.due_on, ReviewCard.step, ReviewCard.question_id).limit(limit)).all()
    # count(due_on) skips the learned ones, whose date is empty.
    total, waiting = db.execute(_cards(user_id, func.count(), func.count(ReviewCard.due_on))).one()
    next_due = db.scalar(_cards(user_id, func.min(ReviewCard.due_on)).where(ReviewCard.due_on > dhaka_today()))
    return [(c, q) for c, q in due], {"due": due_count(db, user_id), "learning": waiting, "learned": total - waiting, "next_due": next_due}


def due_card(db: Session, user_id: uuid.UUID, question_id: uuid.UUID) -> tuple[ReviewCard, AssessmentQuestion] | None:
    """The card, locked, so a double click is marked once."""
    row = db.execute(_cards(user_id, ReviewCard, AssessmentQuestion).where(ReviewCard.question_id == question_id, ReviewCard.due_on <= dhaka_today())
                     .with_for_update(of=ReviewCard).execution_options(populate_existing=True)).first()
    return (row[0], row[1]) if row else None


def move(card: ReviewCard, correct: bool) -> None:
    """A right answer sends the card further away; a wrong one brings it back tomorrow and starts the count again."""
    card.step = card.step + 1 if correct else 0
    card.due_on = next_date(card.step)


def next_date(step: int) -> date | None:
    if step > len(INTERVALS):
        return None
    return dhaka_today() + timedelta(days=INTERVALS[max(step, 1) - 1])
