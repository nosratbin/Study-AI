"""How often one person may ask the AI. Tutor messages are counted from their stored rows (routes/ai.py); the calls that store
nothing (practice quizzes, coach, interviews, career plans, project suggestions) are counted here, in the database: the server's
memory is lost on every restart, and the free AI quotas are shared by everyone."""

from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.rate_limit import limiter
from app.models import AIDailyUse, User
from app.schemas.growth import dhaka_today

# kind: (uses a day, what the person reads when they are used up)
DAILY = {
    "quiz": (30, "You've reached today's practice quiz limit. Please come back tomorrow."),
    "coach": (40, "You've used today's AI coach allowance. Please come back tomorrow."),  # plans and interview turns
    "suggestions": (30, "You've reached today's limit for AI suggestions. Please come back tomorrow."),  # career plans, project feedback
}


def check_pace(user: User) -> None:
    wait = limiter.hit(f"ai:{user.id}", get_settings().ai_messages_per_minute, 60)
    if wait is not None:
        raise ApiError(429, "rate_limited", "You're asking quickly. Please wait a moment.", headers={"Retry-After": str(int(wait) + 1)})


def count_use(db: Session, user: User, kind: str) -> None:
    """Count one call, or refuse it. The caller commits right after, before calling the model."""
    limit, message = DAILY[kind]
    if user.is_guest:
        limit = min(limit, get_settings().guest_ai_messages_per_day)
    insert = (postgresql if db.get_bind().dialect.name == "postgresql" else sqlite).insert
    stmt = insert(AIDailyUse).values(user_id=user.id, kind=kind, day=dhaka_today(), uses=1)
    # One statement, so two requests at once can't both take the last use. No row comes back when the limit is reached.
    stmt = stmt.on_conflict_do_update(index_elements=["user_id", "kind", "day"], set_={"uses": AIDailyUse.uses + 1}, where=AIDailyUse.uses < limit)
    if db.scalar(stmt.returning(AIDailyUse.uses)) is None:
        raise ApiError(429, "ai_daily_limit", message)
