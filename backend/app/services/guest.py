"""Guest mode for the competition: one click signs a visitor in as a student, teacher or admin.

- Guest students are throwaway accounts, one per click, so visitors never see each other's tutor chats or notes.
  They are deleted GUEST_STUDENT_HOURS after creation (checked on each new guest sign-in).
- Guest teacher and admin are shared accounts and read-only (enforced in core/deps.py).
- Audience split: guest staff only see guest students, and real staff never see guests (`audience`).
  A few sample students with progress, a submitted project and a pending achievement, and two teachers waiting to be
  verified, give guest staff something to look at. Everything guest-related uses the reserved .invalid domain, so no mail is ever sent.
"""

import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Role, StudentProfile, TeacherProfile, User
from app.models.enums import EducationLevel, Language
from app.services import samples

DOMAIN = "guest.iccheghuri.invalid"
STUDENT_PREFIX = "guest-s-"

STAFF = {
    Role.teacher: ("guest-teacher", "Guest Teacher"),
    Role.admin: ("guest-admin", "Guest Admin"),
}

SAMPLES = samples.PEOPLE[:samples.GUEST_COUNT]
SAMPLES_FRESH = timedelta(days=3)  # older than this and "active this week" would look empty


def audience(viewer: User):
    """SQL condition on User: guests see only guests, real staff see only real users."""
    return User.is_guest.is_(bool(viewer.is_guest))


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)  # SQLite drops tzinfo


def ensure_staff(db: Session, role: Role) -> User:
    local, name = STAFF[role]
    email = f"{local}@{DOMAIN}"
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, full_name=name, role=role, is_guest=True, email_verified_at=_now())
        if role == Role.teacher:
            user.teacher_profile = TeacherProfile(institution="IccheGhuri guest mode", expertise=["AI", "Python"], is_verified=True)
        db.add(user)
        db.flush()
    ensure_samples(db)
    return user


def create_student(db: Session, level: EducationLevel) -> User:
    cleanup(db)
    user = User(email=f"{STUDENT_PREFIX}{secrets.token_hex(6)}@{DOMAIN}", full_name="Guest Student", role=Role.student,
                is_guest=True, email_verified_at=_now())
    user.student_profile = StudentProfile(
        education_level=level, recommended_level=level, institution="Guest", preferred_language=Language.en,
        interests=["Python", "Machine Learning"], onboarding_completed=True,
    )
    db.add(user)
    db.flush()
    return user


def cleanup(db: Session) -> int:
    """Delete throwaway guest students past their lifetime. Related rows go with them (ON DELETE CASCADE)."""
    cutoff = _now() - timedelta(hours=get_settings().guest_student_hours)
    ids = db.scalars(select(User.id).where(User.is_guest.is_(True), User.role == Role.student,
                                           User.email.like(f"{STUDENT_PREFIX}%"), User.created_at < cutoff)).all()
    if ids:
        db.execute(delete(User).where(User.id.in_(ids)))
    return len(ids)


def ensure_samples(db: Session) -> None:
    """Create the sample students, and rebuild them once their activity looks old."""
    mine = User.email.like(f"{samples.SAMPLE_PREFIX}%@{DOMAIN}")
    newest = db.scalar(select(func.max(User.last_login_at)).where(mine))
    count = db.scalar(select(func.count()).select_from(User).where(mine))
    applicants = User.email.like(f"{samples.APPLICANT_PREFIX}%@{DOMAIN}")
    if count == len(SAMPLES) and db.scalar(select(User.id).where(applicants).limit(1)) and newest and _aware(newest) > _now() - SAMPLES_FRESH:
        return
    try:
        with db.begin_nested():
            db.execute(delete(User).where(or_(mine, applicants)))
            samples.add_students(db, SAMPLES, domain=DOMAIN, is_guest=True)
            samples.add_applicants(db, domain=DOMAIN)
    except IntegrityError:
        pass  # another guest signed in at the same moment and created them
