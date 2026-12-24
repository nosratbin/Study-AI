"""Mistake review: practise the questions you got wrong until they stick (services/review.py)."""

import uuid

from fastapi import APIRouter, Query

from app.core.deps import DbSession, StudentUser
from app.core.errors import ApiError
from app.schemas.learning import ReviewAnswerIn, ReviewAnswerOut, ReviewCardOut, ReviewDeckOut
from app.services import review as svc

router = APIRouter(prefix="/review", tags=["mistake review"])


@router.get("", response_model=ReviewDeckOut)
def get_deck(user: StudentUser, db: DbSession, limit: int = Query(default=10, ge=1, le=50)):
    svc.backfill(db, user.id)
    cards, counts = svc.deck(db, user.id, limit)
    return ReviewDeckOut(**counts, cards=[
        ReviewCardOut(question_id=str(q.id), prompt=q.prompt, options=q.options, topic_tag=q.topic_tag,
                      assessment_title=q.assessment.title, step=c.step) for c, q in cards])


@router.post("/{question_id}/answer", response_model=ReviewAnswerOut)
def answer(question_id: uuid.UUID, body: ReviewAnswerIn, user: StudentUser, db: DbSession):
    """Marks one card. It isn't due again today, so the options can't be tried one after another."""
    row = svc.due_card(db, user.id, question_id)
    if not row:
        raise ApiError(404, "card_not_due", "This question isn't up for review right now.")
    card, q = row
    if body.option >= len(q.options):
        raise ApiError(422, "validation_error", "Pick one of the answers.")
    correct = body.option == q.correct_option
    svc.move(card, correct)
    db.commit()
    return ReviewAnswerOut(is_correct=correct, explanation=q.explanation, step=card.step, due_on=card.due_on)
