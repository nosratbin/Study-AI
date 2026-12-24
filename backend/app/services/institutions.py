"""Business & Revenue phase 3: institutional licences, membership, bulk enrolment and institution analytics.

Rules
- One institution per account. Students take a seat, teachers and admins don't.
- Nobody is enrolled without consent: students join with the institution's join code, or accept an invite.
- A student gets the licence plan while the institution is verified and a licence is running (Bangladesh days).
- Institution staff see academic data for their own students only: never MindCare, planner tasks or email addresses.
"""

import re
import secrets
import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ApiError
from app.models import (
    AssessmentResult,
    Certificate,
    Course,
    Institution,
    InstitutionAssignment,
    InstitutionInvite,
    InstitutionLicense,
    InstitutionMember,
    LearningProgress,
    Lesson,
    Role,
    SubscriptionPlan,
    User,
)
from app.models.enums import InstitutionStatus, InviteStatus, MemberRole, ProgressStatus
from app.services.billing import add_months, aware
from app.services.notify import notify
from app.services.revenue import DHAKA, local_day
from app.services.teachers import set_role

EMAIL_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I/L


def today() -> date:
    return datetime.now(DHAKA).date()


def new_join_code(db: Session) -> str:
    while True:
        code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
        if not db.scalar(select(Institution.id).where(Institution.join_code == code)):
            return code


def normalise_code(code: str) -> str:
    return re.sub(r"[\s-]", "", code).upper()


# ---------- licences ----------


def license_state(lic: InstitutionLicense, on: date | None = None) -> str:
    on = on or today()
    if lic.canceled_at:
        return "canceled"
    if on < lic.starts_on:
        return "scheduled"
    if on > lic.ends_on:
        return "expired"
    return "active"


def active_license(db: Session, institution_id: uuid.UUID, on: date | None = None) -> InstitutionLicense | None:
    on = on or today()
    return db.scalar(select(InstitutionLicense).where(
        InstitutionLicense.institution_id == institution_id, InstitutionLicense.canceled_at.is_(None),
        InstitutionLicense.starts_on <= on, InstitutionLicense.ends_on >= on,
    ).order_by(InstitutionLicense.starts_on.desc()))


def active_licenses(db: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, InstitutionLicense]:
    """`active_license` for many institutions in one query."""
    on = today()
    rows = db.scalars(select(InstitutionLicense).where(
        InstitutionLicense.institution_id.in_(ids), InstitutionLicense.canceled_at.is_(None),
        InstitutionLicense.starts_on <= on, InstitutionLicense.ends_on >= on).order_by(InstitutionLicense.starts_on))
    return {lic.institution_id: lic for lic in rows}  # later rows win: the newest licence


def check_no_overlap(db: Session, institution_id: uuid.UUID, starts_on: date, ends_on: date, ignore: uuid.UUID | None = None) -> None:
    """Two licences at once would count the same students' plan, and its revenue, twice."""
    stmt = select(InstitutionLicense.id).where(
        InstitutionLicense.institution_id == institution_id, InstitutionLicense.canceled_at.is_(None),
        InstitutionLicense.starts_on <= ends_on, InstitutionLicense.ends_on >= starts_on)
    if ignore:
        stmt = stmt.where(InstitutionLicense.id != ignore)
    if db.scalar(stmt.limit(1)):
        raise ApiError(409, "license_overlap", "Another licence covers some of these dates. Change or renew that one instead.")


def _plus_months(d: date, months: int) -> date:
    return add_months(datetime(d.year, d.month, d.day, tzinfo=UTC), months).date()


def term_months(lic: InstitutionLicense) -> float:
    """Length of the term in calendar months (1 Jan to 31 Dec is exactly 12), at least one, for MRR."""
    end = lic.ends_on + timedelta(days=1)  # exclusive
    months = (end.year - lic.starts_on.year) * 12 + end.month - lic.starts_on.month
    while months > 0 and _plus_months(lic.starts_on, months) > end:
        months -= 1
    extra = (end - _plus_months(lic.starts_on, months)).days / (365.25 / 12)
    return max(1.0, months + extra)


def monthly_value(lic: InstitutionLicense) -> float:
    return lic.amount / term_months(lic) if lic.paid_at else 0.0


def seats_used(db: Session, institution_id: uuid.UUID) -> int:
    return db.scalar(select(func.count()).select_from(InstitutionMember).where(
        InstitutionMember.institution_id == institution_id, InstitutionMember.role == MemberRole.student)) or 0


def seat_counts(db: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not ids:
        return {}
    return dict(db.execute(select(InstitutionMember.institution_id, func.count()).where(
        InstitutionMember.institution_id.in_(ids), InstitutionMember.role == MemberRole.student)
        .group_by(InstitutionMember.institution_id)).all())


def new_invoice_number(lic: InstitutionLicense, when: datetime) -> str:
    return f"INS-{when.astimezone(DHAKA):%Y%m}-{lic.id.hex[:6].upper()}"


def institution_admin_ids(db: Session, institution_id: uuid.UUID) -> list[uuid.UUID]:
    return list(db.scalars(select(InstitutionMember.user_id).where(
        InstitutionMember.institution_id == institution_id, InstitutionMember.role == MemberRole.admin)))


def record_payment(db: Session, lic: InstitutionLicense, method: str, reference: str | None, paid_on: date | None) -> InstitutionLicense:
    if lic.paid_at:
        raise ApiError(409, "already_paid", "This licence is already marked as paid.")
    if lic.canceled_at:
        raise ApiError(409, "license_canceled", "This licence was canceled.")
    now = datetime.now(UTC)
    when = datetime(paid_on.year, paid_on.month, paid_on.day, 12, tzinfo=DHAKA) if paid_on and paid_on < today() else now
    lic.paid_at = when
    lic.payment_method = method
    lic.payment_ref = (reference or "").strip() or None
    lic.invoice_number = new_invoice_number(lic, when)
    for uid in institution_admin_ids(db, lic.institution_id):
        notify(db, uid, "Licence payment received", f"Invoice {lic.invoice_number} for {lic.seats} seats is ready.",
               kind="info", link=f"/institution/invoices/{lic.id}")
    db.commit()
    return lic


def renew(db: Session, lic: InstitutionLicense, months: int, seats: int | None, amount: int | None, admin: User) -> InstitutionLicense:
    later = db.scalar(select(InstitutionLicense.id).where(
        InstitutionLicense.institution_id == lic.institution_id, InstitutionLicense.canceled_at.is_(None),
        InstitutionLicense.starts_on > lic.ends_on))
    if later:
        raise ApiError(409, "already_renewed", "A later licence is already scheduled for this institution.")
    start = lic.ends_on + timedelta(days=1)
    if start < today():
        start = today()
    end = _plus_months(start, months) - timedelta(days=1)
    new = InstitutionLicense(institution_id=lic.institution_id, plan_id=lic.plan_id, seats=seats or lic.seats,
                             amount=lic.amount if amount is None else amount, currency=lic.currency, starts_on=start, ends_on=end,
                             contract_ref=lic.contract_ref, renewed_from_id=lic.id, created_by=admin.id)
    db.add(new)
    db.commit()
    return new


# ---------- entitlement ----------


def membership(db: Session, user_id: uuid.UUID) -> InstitutionMember | None:
    return db.scalar(select(InstitutionMember).where(InstitutionMember.user_id == user_id))


def covering_license(db: Session, user: User) -> InstitutionLicense | None:
    """The licence that gives this student a plan right now, if any."""
    if user.role != Role.student:
        return None
    m = membership(db, user.id)
    if not m or m.role != MemberRole.student or m.institution.status != InstitutionStatus.verified:
        return None
    return active_license(db, m.institution_id)


def covering_licenses(db: Session, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, InstitutionLicense]:
    """`covering_license` for many students in one query. Pass students only."""
    on = today()
    rows = db.execute(
        select(InstitutionMember.user_id, InstitutionLicense)
        .join(InstitutionLicense, InstitutionLicense.institution_id == InstitutionMember.institution_id)
        .join(Institution, Institution.id == InstitutionMember.institution_id)
        .where(InstitutionMember.user_id.in_(user_ids), InstitutionMember.role == MemberRole.student,
               Institution.status == InstitutionStatus.verified, InstitutionLicense.canceled_at.is_(None),
               InstitutionLicense.starts_on <= on, InstitutionLicense.ends_on >= on)
        .order_by(InstitutionLicense.starts_on)  # later rows win: the newest licence, as in active_license
    )
    return {uid: lic for uid, lic in rows}


# ---------- joining ----------


def _check_can_join(db: Session, user: User, inst: Institution, role: MemberRole) -> None:
    if user.is_guest:
        raise ApiError(403, "guest_read_only", "Guest accounts can't join an institution. Create a free account first.")
    if role == MemberRole.student:  # one join at a time per institution, so two students can't both take the last seat
        db.execute(select(Institution.id).where(Institution.id == inst.id).with_for_update(key_share=True))
    current = membership(db, user.id)
    if current:
        if current.institution_id == inst.id:
            raise ApiError(409, "already_member", f"You're already a member of {inst.name}.")
        raise ApiError(409, "member_elsewhere", f"You're a member of {current.institution.name}. Leave it first to join another institution.")
    if inst.status != InstitutionStatus.verified:
        raise ApiError(409, "institution_not_verified", f"{inst.name} hasn't been verified by IccheGhuri yet.")
    if role == MemberRole.student:
        if user.role != Role.student:
            raise ApiError(409, "not_a_student_account", "Only student accounts can join as a student.")
        lic = active_license(db, inst.id)
        if not lic:
            raise ApiError(409, "no_active_license", f"{inst.name} has no active licence right now. Ask your institution.")
        if seats_used(db, inst.id) >= lic.seats:
            raise ApiError(409, "seats_full", f"All {lic.seats} seats at {inst.name} are taken. Ask your institution to add seats.")
    elif user.role != Role.teacher:
        raise ApiError(409, "not_a_teacher_account",
                       "Institution staff need a teacher account. Invite them as staff instead, and accepting makes it one.")


def add_member(db: Session, user: User, inst: Institution, role: MemberRole, added_by: uuid.UUID | None) -> InstitutionMember:
    _check_can_join(db, user, inst, role)
    m = InstitutionMember(institution_id=inst.id, user_id=user.id, role=role, added_by=added_by)
    db.add(m)
    db.flush()
    if role == MemberRole.student:
        for uid in institution_admin_ids(db, inst.id):
            notify(db, uid, "A student joined", f"{user.full_name} joined {inst.name}.", link="/institution")
    return m


def join_with_code(db: Session, user: User, code: str) -> InstitutionMember:
    inst = db.scalar(select(Institution).where(Institution.join_code == normalise_code(code)))
    if not inst:
        raise ApiError(404, "invalid_code", "That code doesn't match any institution.",
                       details=[{"field": "code", "message": "Check the code with your institution"}])
    m = add_member(db, user, inst, MemberRole.student, None)
    pending = db.scalar(select(InstitutionInvite).where(InstitutionInvite.institution_id == inst.id,
                                                        InstitutionInvite.email == user.email.lower(),
                                                        InstitutionInvite.status == InviteStatus.pending))
    if pending:
        pending.status, pending.responded_at = InviteStatus.accepted, datetime.now(UTC)
    db.commit()
    return m


def respond_invite(db: Session, user: User, invite: InstitutionInvite, accept: bool, become_teacher: bool = False) -> InstitutionInvite:
    """`become_teacher`: the person agreed that a staff invite turns their student account into a teacher account. They see this
    institution's students, and stay unverified: courses and reviews need IccheGhuri's own check."""
    if invite.email != user.email.lower() or invite.status != InviteStatus.pending:
        raise ApiError(404, "invite_not_found", "This invite isn't open any more.")
    if accept:
        if (invite.role != MemberRole.student and user.role == Role.student and not user.is_guest
                and invite.institution.status == InstitutionStatus.verified and not membership(db, user.id)):
            if user.student_profile and user.student_profile.is_minor:
                raise ApiError(403, "adults_only", "Staff accounts are for adults, and your profile says you are under 18.")
            if not become_teacher:
                raise ApiError(409, "confirm_teacher_account", "Accepting turns this into a teacher account. Open the invite on the IccheGhuri "
                                                               "website to confirm.")
            set_role(db, user, Role.teacher)
            user.teacher_profile.institution = invite.institution.name
        add_member(db, user, invite.institution, invite.role, invite.invited_by)
    invite.status = InviteStatus.accepted if accept else InviteStatus.declined
    invite.responded_at = datetime.now(UTC)
    db.commit()
    return invite


def leave(db: Session, m: InstitutionMember) -> None:
    if m.role == MemberRole.admin and len(institution_admin_ids(db, m.institution_id)) <= 1:
        raise ApiError(409, "last_admin", "You're the only admin. Ask IccheGhuri to add another admin before you leave.")
    db.delete(m)
    db.commit()


def split_emails(raw: list[str]) -> list[str]:
    """Emails from pasted text or a CSV column: split on commas, semicolons and whitespace; lower-case; de-duplicate."""
    seen: dict[str, None] = {}
    for chunk in raw:
        for e in re.split(r"[\s,;]+", chunk or ""):
            e = e.strip().strip("<>\"'").lower()
            if e:
                seen.setdefault(e, None)
    return list(seen)


def bulk_invite(db: Session, inst: Institution, emails: list[str], role: MemberRole, inviter: User) -> dict:
    created: list[str] = []
    skipped: list[dict] = []
    users = {u.email.lower(): u for u in db.scalars(select(User).where(func.lower(User.email).in_(emails)))} if emails else {}
    members = {m.user_id: m for m in db.scalars(select(InstitutionMember).where(
        InstitutionMember.user_id.in_([u.id for u in users.values()])))} if users else {}
    existing = {i.email: i for i in db.scalars(select(InstitutionInvite).where(
        InstitutionInvite.institution_id == inst.id, InstitutionInvite.email.in_(emails)))} if emails else {}
    for email in emails:
        if not EMAIL_RE.match(email) or len(email) > 320:
            skipped.append({"email": email, "reason": "Not a valid email address"})
            continue
        u = users.get(email)
        m = members.get(u.id) if u else None
        if m and m.institution_id == inst.id:
            skipped.append({"email": email, "reason": "Already a member"})
            continue
        if u and role == MemberRole.student and u.role != Role.student:
            skipped.append({"email": email, "reason": "This is a staff account, not a student account"})
            continue
        if u and role != MemberRole.student and u.role == Role.admin:
            skipped.append({"email": email, "reason": "IccheGhuri admins can't join an institution"})
            continue
        inv = existing.get(email)
        if inv and inv.status == InviteStatus.pending:
            skipped.append({"email": email, "reason": "Already invited"})
            continue
        if inv:
            inv.status, inv.role, inv.invited_by, inv.responded_at = InviteStatus.pending, role, inviter.id, None
        else:
            db.add(InstitutionInvite(institution_id=inst.id, email=email, role=role, invited_by=inviter.id))
        if u:
            notify(db, u.id, f"Invitation from {inst.name}",
                   f"{inst.name} invited you to join as {'a student' if role == MemberRole.student else 'staff'}.",
                   link="/institution" if role == MemberRole.student or u.role != Role.student else "/teach")
        created.append(email)
    db.commit()
    return {"invited": created, "skipped": skipped}


# ---------- analytics (academic only) ----------


def student_ids(db: Session, institution_id: uuid.UUID) -> list[uuid.UUID]:
    return list(db.scalars(select(InstitutionMember.user_id).where(
        InstitutionMember.institution_id == institution_id, InstitutionMember.role == MemberRole.student)))


def students(db: Session, institution_id: uuid.UUID) -> list[User]:
    ids = student_ids(db, institution_id)
    if not ids:
        return []
    return list(db.scalars(select(User).where(User.id.in_(ids), User.is_active.is_(True))
                           .options(selectinload(User.student_profile)).order_by(User.full_name, User.id)))


def assignment_progress(db: Session, institution_id: uuid.UUID, ids: list[uuid.UUID] | None = None) -> list[dict]:
    """Each assigned course with how many of the institution's students finished it (all lessons done)."""
    ids = student_ids(db, institution_id) if ids is None else ids
    rows = db.execute(select(InstitutionAssignment, Course).join(Course, Course.id == InstitutionAssignment.course_id)
                      .where(InstitutionAssignment.institution_id == institution_id)
                      .order_by(InstitutionAssignment.due_on.is_(None), InstitutionAssignment.due_on, Course.title)).all()
    if not rows:
        return []
    course_ids = [c.id for _, c in rows]
    lesson_counts = dict(db.execute(select(Lesson.course_id, func.count(Lesson.id)).where(Lesson.course_id.in_(course_ids))
                                    .group_by(Lesson.course_id)).all())
    done: dict = defaultdict(set)
    started: dict = defaultdict(set)
    if ids:
        for uid, cid in db.execute(select(Certificate.user_id, Certificate.course_id).where(
                Certificate.user_id.in_(ids), Certificate.course_id.in_(course_ids))):
            done[cid].add(uid)
        for uid, cid in db.execute(select(LearningProgress.user_id, LearningProgress.course_id).where(
                LearningProgress.user_id.in_(ids), LearningProgress.course_id.in_(course_ids)).distinct()):
            started[cid].add(uid)
    return [{
        "id": str(a.id), "course_id": str(c.id), "course_title": c.title, "course_slug": c.slug,
        "lesson_count": lesson_counts.get(c.id, 0), "note": a.note, "due_on": a.due_on,
        "students": len(ids), "started": len(started[c.id] | done[c.id]), "completed": len(done[c.id]),
        "done_by": done[c.id], "created_at": aware(a.created_at),
    } for a, c in rows]


def analytics(db: Session, institution_id: uuid.UUID) -> dict:
    ids = student_ids(db, institution_id)
    now = datetime.now(UTC)
    window = now - timedelta(days=30)
    day0 = local_day(now) - timedelta(days=29)
    series = {(day0 + timedelta(days=i)).isoformat(): 0 for i in range(30)}
    active_7d = set()
    lessons_30d = 0
    avg = None
    if ids:
        for uid, at in db.execute(select(LearningProgress.user_id, LearningProgress.completed_at).where(
                LearningProgress.user_id.in_(ids), LearningProgress.status == ProgressStatus.completed,
                LearningProgress.lesson_id.is_not(None), LearningProgress.completed_at >= window)):
            key = local_day(at).isoformat()
            if key in series:
                series[key] += 1
                lessons_30d += 1
        week = now - timedelta(days=7)
        active_7d = set(db.scalars(select(LearningProgress.user_id).where(
            LearningProgress.user_id.in_(ids), LearningProgress.updated_at >= week)))
        scores = db.execute(select(AssessmentResult.score, AssessmentResult.max_score).where(
            AssessmentResult.user_id.in_(ids), AssessmentResult.completed_at.is_not(None))).all()
        pcts = [round(100 * s / m) for s, m in scores if m]
        avg = round(sum(pcts) / len(pcts)) if pcts else None
    certs = db.scalar(select(func.count()).select_from(Certificate).where(Certificate.user_id.in_(ids))) if ids else 0
    return {
        "students": len(ids), "active_7d": len(active_7d), "lessons_30d": lessons_30d, "avg_assessment": avg,
        "courses_completed": certs or 0, "daily_lessons": [{"day": d, "count": c} for d, c in series.items()],
    }


def plan_name(db: Session, plan_id: uuid.UUID) -> str:
    p = db.get(SubscriptionPlan, plan_id)
    return p.name if p else "Plan"
