"""In-app notifications.

Producers call `notify()` inside their own transaction (the caller commits). Notification text must never contain
MindCare content: well-being data stays inside MindCare.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Notification, Opportunity, SavedOpportunity, Subscription
from app.models.enums import SubscriptionStatus, VerificationStatus

KINDS = {"info", "project", "achievement", "certificate", "deadline", "announcement", "career"}
DEADLINE_WINDOW = timedelta(days=3)


def clamp(title: str, body: str = "", kind: str = "info") -> dict:
    """Column limits are enforced on Postgres (not SQLite), so every producer goes through this."""
    return {"title": title[:200], "body": body[:2000], "kind": kind if kind in KINDS else "info"}


def notify(db: Session, user_id: uuid.UUID, title: str, body: str = "", *, kind: str = "info", link: str | None = None) -> Notification:
    n = Notification(user_id=user_id, link=link, **clamp(title, body, kind))
    db.add(n)
    return n


def _when(due: datetime, now: datetime) -> str:
    """today / tomorrow / in 3 days, counting calendar days in Bangladesh time."""
    due = due if due.tzinfo else due.replace(tzinfo=UTC)
    bd = timedelta(hours=6)
    days = max(0, ((due + bd).date() - (now + bd).date()).days)
    return "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"


def _remind(db: Session, user_id: uuid.UUID, key: str, title: str, body: str, link: str) -> int:
    """Add a reminder unless a parallel request just did: the unique key wins."""
    try:
        with db.begin_nested():
            notify(db, user_id, title, body, kind="deadline", link=link).dedupe_key = key
        return 1
    except IntegrityError:
        return 0


def sync_plan_reminder(db: Session, user_id: uuid.UUID) -> int:
    """One reminder in the last 3 days of a paid plan, because nothing renews by itself. Cancelling the plan stops it."""
    now = datetime.now(UTC)
    sub = db.scalar(select(Subscription).where(
        Subscription.user_id == user_id, Subscription.status == SubscriptionStatus.active, Subscription.cancel_at_period_end.is_(False),
        Subscription.current_period_end > now, Subscription.current_period_end <= now + DEADLINE_WINDOW))
    if not sub:
        return 0
    key = f"plan-end:{sub.id}:{sub.current_period_end:%Y-%m-%d}"  # a renewed plan ends on another day and is reminded again
    if db.scalar(select(Notification.id).where(Notification.user_id == user_id, Notification.dedupe_key == key)):
        return 0
    body = ("Your scholarship is ending. After that you move to the Free plan, and your progress stays." if sub.sponsored else
            "It doesn't renew by itself. Renew to keep your plan, or move to Free and keep your progress.")
    return _remind(db, user_id, key, f"{sub.plan.name} ends {_when(sub.current_period_end, now)}", body, "/billing")


def sync_deadline_reminders(db: Session, user_id: uuid.UUID) -> int:
    """Lazily create one reminder per saved, verified opportunity whose deadline is within 3 days.

    Called when the student opens notifications, so no background scheduler is needed. Idempotent: an existing
    deadline notification for the same opportunity is never duplicated.
    """
    now = datetime.now(UTC)
    rows = db.execute(
        select(Opportunity.id, Opportunity.title, Opportunity.deadline)
        .join(SavedOpportunity, SavedOpportunity.opportunity_id == Opportunity.id)
        .where(
            SavedOpportunity.user_id == user_id,
            Opportunity.verification_status == VerificationStatus.verified,
            Opportunity.deadline.is_not(None),
            Opportunity.deadline >= now,
            Opportunity.deadline <= now + DEADLINE_WINDOW,
        )
    ).all()
    if not rows:
        return 0
    keys = {f"deadline:{oid}": (oid, title, deadline) for oid, title, deadline in rows}
    # Dismissed reminders keep their row (dismissed_at), so they never come back.
    existing = set(db.scalars(select(Notification.dedupe_key).where(
        Notification.user_id == user_id, Notification.dedupe_key.in_(list(keys)))).all())
    created = 0
    for key, (oid, title, deadline) in keys.items():
        if key in existing:
            continue
        created += _remind(db, user_id, key, f"Deadline {_when(deadline, now)}: {title}",
                           "Check the official page and finish your application in time.", f"/opportunities-hub/{oid}")
    return created
