"""Teacher accounts: who may apply, how the claim is checked, and what changes with the role.

Nobody becomes a teacher alone. There are two ways in, and each has a person behind it:
- An application (`TeacherApplication`): the applicant gives something to check, a code proves their work email, and an
  IccheGhuri admin approves it after confirming the job itself. A work email only shows they belong to the institution:
  students of many universities have one too. Approval opens student progress, course authoring and project reviews.
- A staff invite from an institution IccheGhuri has verified: accepting makes the account a teacher account that sees that
  institution's students in the portal. The rest still needs the application, where the invite counts as the job check.
"""

import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.models import Institution, InstitutionInvite, InstitutionMember, Role, TeacherApplication, TeacherProfile, User
from app.models.enums import InstitutionStatus, InviteStatus, MemberRole, TeacherApplicationStatus
from app.services.email import Mail
from app.services.opportunities import aware
from app.services.verification import MAX_ATTEMPTS, hash_code, work_email_mail

MAX_PER_DAY = 5  # applications one person can send in 24 hours
MAX_CODE_SENDS = 5  # codes for one application, so nobody can flood someone else's inbox
_S = TeacherApplicationStatus


def is_verified(user: User) -> bool:
    return user.role == Role.teacher and bool(user.teacher_profile and user.teacher_profile.is_verified)


def blocked(user: User) -> str | None:
    """Why this account can't apply, or None."""
    if user.is_guest:
        return "Guest accounts can't apply. Create a free account first."
    if user.role == Role.admin:
        return "Admins already have every teacher tool."
    if is_verified(user):
        return "Your teacher account is already verified."
    if user.role == Role.student and user.student_profile and user.student_profile.is_minor:
        return "Teacher accounts are for adults, and your profile says you are under 18. If your birth year is wrong, contact us."
    return None


def latest(db: Session, user_id: uuid.UUID, *, lock: bool = False) -> TeacherApplication | None:
    stmt = select(TeacherApplication).where(TeacherApplication.user_id == user_id).order_by(TeacherApplication.created_at.desc()).limit(1)
    return db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)


def check_may_apply(db: Session, user: User) -> None:
    if reason := blocked(user):
        raise ApiError(403, "cannot_apply", reason)
    db.execute(select(User.id).where(User.id == user.id).with_for_update())  # two requests at once: the second sees the first
    rows = select(func.count()).select_from(TeacherApplication).where(TeacherApplication.user_id == user.id)
    if db.scalar(rows.where(TeacherApplication.status == _S.pending)):
        raise ApiError(409, "application_pending", "You already have an application waiting. Withdraw it to send a new one.")
    if (db.scalar(rows.where(TeacherApplication.created_at > datetime.now(UTC) - timedelta(days=1))) or 0) >= MAX_PER_DAY:
        raise ApiError(429, "too_many_applications", "You've applied several times today. Try again tomorrow.")


# ---------- work email ----------


def resend_after(a: TeacherApplication) -> int:
    if a.work_email_verified_at or not a.code_sent_at:
        return 0
    elapsed = (datetime.now(UTC) - aware(a.code_sent_at)).total_seconds()
    return max(0, int(get_settings().email_resend_seconds - elapsed))


def new_code(user: User, a: TeacherApplication) -> Mail:
    """Replace the code for the work email and return the mail to send. The caller commits."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    a.code_hash, a.code_sent_at, a.code_attempts, a.code_sends = hash_code(code), datetime.now(UTC), 0, (a.code_sends or 0) + 1
    return work_email_mail(user, a.work_email, code)


def check_code(a: TeacherApplication, code: str) -> str | None:
    """None when the code is right, else 'invalid', 'expired' or 'locked', like verification.check_code."""
    if not a.code_hash or not a.code_sent_at or aware(a.code_sent_at) + timedelta(minutes=get_settings().email_code_minutes) < datetime.now(UTC):
        return "expired"
    if a.code_attempts >= MAX_ATTEMPTS:
        return "locked"
    if not hmac.compare_digest(a.code_hash, hash_code(code)):
        a.code_attempts += 1
        return "locked" if a.code_attempts >= MAX_ATTEMPTS else "invalid"
    a.work_email_verified_at, a.code_hash = datetime.now(UTC), None
    return None


# ---------- what an admin can lean on ----------


def vouched_by(db: Session, user: User) -> str | None:
    """A verified institution that already counts this person as staff, or has invited their address as staff."""
    if user.is_guest:
        return None
    member = db.scalar(select(Institution.name).join(InstitutionMember, InstitutionMember.institution_id == Institution.id).where(
        InstitutionMember.user_id == user.id, InstitutionMember.role != MemberRole.student, Institution.status == InstitutionStatus.verified))
    return member or db.scalar(select(Institution.name).join(InstitutionInvite, InstitutionInvite.institution_id == Institution.id).where(
        InstitutionInvite.email == user.email.lower(), InstitutionInvite.role != MemberRole.student,
        InstitutionInvite.status == InviteStatus.pending, Institution.status == InstitutionStatus.verified).limit(1))


def work_email_taken(db: Session, a: TeacherApplication) -> bool:
    if not a.work_email:
        return False
    other_login = select(User.id).where(User.email == a.work_email, User.id != a.user_id)
    other_teacher = select(TeacherApplication.id).where(TeacherApplication.work_email == a.work_email, TeacherApplication.user_id != a.user_id,
                                                        TeacherApplication.status == _S.approved)
    return bool(db.scalar(select(or_(other_login.exists(), other_teacher.exists()))))


# ---------- role ----------


def set_role(db: Session, user: User, role: Role) -> None:
    """Change the role and what hangs on it. A new teacher always starts unverified, even if they were verified before."""
    user.role = role
    if role == Role.teacher:
        if user.teacher_profile:
            user.teacher_profile.is_verified = False
        else:
            user.teacher_profile = TeacherProfile(is_verified=False)
    # A student seat isn't a staff membership, or the other way round: the old one would keep a seat or show the wrong people.
    m = db.scalar(select(InstitutionMember).where(InstitutionMember.user_id == user.id))
    if m and (m.role == MemberRole.student) != (role == Role.student):
        db.delete(m)
    db.flush()
