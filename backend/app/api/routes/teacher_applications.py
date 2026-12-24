"""Becoming a verified teacher: the applicant's side (`/teacher-application`) and the admin queue (`/admin/teacher-applications`)."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.core.deps import AdminUser, CurrentUser, DbSession
from app.core.errors import ApiError
from app.core.rate_limit import client_ip, rate_limit
from app.models import AuditLog, Role, TeacherApplication, User
from app.models.enums import TeacherApplicationStatus as Status
from app.schemas.teachers import (
    ApproveIn, RejectIn, TeacherApplicationAdminOut, TeacherApplicationIn, TeacherApplicationOut, TeacherApplicationPage, TeacherApplicationState,
    WorkEmailCodeIn,
)
from app.services import email as mailer
from app.services import teachers as svc
from app.services.guest import audience
from app.services.notify import notify
from app.services.opportunities import aware
from app.services.verification import teacher_decision_mail

router = APIRouter(prefix="/teacher-application", tags=["teacher applications"])
admin_router = APIRouter(prefix="/admin/teacher-applications", tags=["teacher applications"])
_limit = Depends(rate_limit("teacher-application", 20, 60))


def _audit(db, request: Request, actor: User, action: str, a: TeacherApplication, details: dict) -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target_type="user", target_id=str(a.user_id), details=details, ip=client_ip(request)))


def _state(db, user: User) -> TeacherApplicationState:
    a = svc.latest(db, user.id)
    return TeacherApplicationState(verified=svc.is_verified(user), blocked=svc.blocked(user), application=TeacherApplicationOut(
        id=str(a.id), status=a.status, institution=a.institution, position=a.position, subjects=a.subjects, work_email=a.work_email,
        work_email_verified=bool(a.work_email_verified_at), resend_after=svc.resend_after(a), proof_url=a.proof_url, eiin=a.eiin, note=a.note,
        created_at=aware(a.created_at), decided_at=aware(a.decided_at), reason=a.decision_note if a.status == Status.rejected else None,
    ) if a else None)


def _pending(db, user: User) -> TeacherApplication:
    a = svc.latest(db, user.id, lock=True)
    if not a or a.status != Status.pending:
        raise ApiError(404, "application_not_found", "You have no application waiting.")
    return a


def _require_email_service() -> None:
    s = get_settings()
    if not s.email_enabled and s.environment == "production":
        raise ApiError(503, "email_not_configured", "We can't send the code right now. Leave the work email empty and give a staff page or EIIN.")


# ---------- applicant ----------


@router.get("", response_model=TeacherApplicationState)
def mine(user: CurrentUser, db: DbSession):
    return _state(db, user)


@router.post("", response_model=TeacherApplicationState, status_code=201, dependencies=[_limit])
def submit(body: TeacherApplicationIn, request: Request, tasks: BackgroundTasks, user: CurrentUser, db: DbSession):
    svc.check_may_apply(db, user)
    a = TeacherApplication(user_id=user.id, status=Status.pending, **body.model_dump(exclude={"is_adult"}))
    if a.work_email and a.work_email == user.email.lower() and (user.email_verified_at or user.firebase_uid):
        a.work_email_verified_at = datetime.now(UTC)  # they proved this address when they signed up
    elif a.work_email:
        _require_email_service()
        tasks.add_task(mailer.send, svc.new_code(user, a))
    db.add(a)
    for admin_id in db.scalars(select(User.id).where(User.role == Role.admin, User.is_active.is_(True), User.is_guest.is_(False))).all():
        notify(db, admin_id, "A teacher application is waiting", f"{user.full_name}, {a.institution}.", link="/admin/teachers")
    _audit(db, request, user, "teacher_application.submit", a, {"institution": a.institution})
    db.commit()
    return _state(db, user)


_CODE_ERRORS = {
    "invalid": (400, "invalid_code", "That code is wrong. Check the email and try again."),
    "expired": (400, "code_expired", "That code has expired. Send a new one."),
    "locked": (429, "too_many_attempts", "Too many wrong codes. Send a new one."),
}


@router.post("/code", response_model=TeacherApplicationState, dependencies=[_limit])
def confirm_code(body: WorkEmailCodeIn, user: CurrentUser, db: DbSession):
    a = _pending(db, user)
    if not a.work_email_verified_at:
        problem = svc.check_code(a, body.code)
        db.commit()  # keeps the attempt count too
        if problem:
            raise ApiError(*_CODE_ERRORS[problem])
    return _state(db, user)


@router.post("/code/resend", response_model=TeacherApplicationState, dependencies=[_limit])
def resend_code(tasks: BackgroundTasks, user: CurrentUser, db: DbSession):
    a = _pending(db, user)
    if a.work_email and not a.work_email_verified_at and not svc.resend_after(a):
        _require_email_service()
        if a.code_sends >= svc.MAX_CODE_SENDS:
            raise ApiError(429, "too_many_codes", "We've sent several codes already. Check the address, then withdraw and apply again if it's wrong.")
        tasks.add_task(mailer.send, svc.new_code(user, a))
        db.commit()
    return _state(db, user)


@router.post("/withdraw", response_model=TeacherApplicationState, dependencies=[_limit])
def withdraw(request: Request, user: CurrentUser, db: DbSession):
    a = _pending(db, user)
    a.status, a.decided_at, a.code_hash = Status.withdrawn, datetime.now(UTC), None
    _audit(db, request, user, "teacher_application.withdraw", a, {})
    db.commit()
    return _state(db, user)


# ---------- admin ----------


def _admin_out(db, a: TeacherApplication) -> TeacherApplicationAdminOut:
    u = a.user
    decider = db.get(User, a.decided_by) if a.decided_by else None
    earlier = db.scalar(select(func.count()).select_from(TeacherApplication).where(TeacherApplication.user_id == u.id,
                                                                                   TeacherApplication.created_at < a.created_at)) or 0
    return TeacherApplicationAdminOut(
        id=str(a.id), status=a.status, full_name=u.full_name, email=u.email, account_created_at=aware(u.created_at), institution=a.institution,
        position=a.position, subjects=a.subjects, work_email=a.work_email, work_email_verified=bool(a.work_email_verified_at),
        work_email_taken=svc.work_email_taken(db, a), proof_url=a.proof_url, eiin=a.eiin, note=a.note, vouched_by=svc.vouched_by(db, u),
        earlier=earlier, created_at=aware(a.created_at), checks=a.checks or [], decided_by_name=decider.full_name if decider else None,
        decided_at=aware(a.decided_at), decision_note=a.decision_note,
    )


@admin_router.get("", response_model=TeacherApplicationPage)
def applications(admin: AdminUser, db: DbSession, status: Status = Query(default=Status.pending),
                 limit: int = Query(default=10, ge=1, le=50), offset: int = Query(default=0, ge=0)):
    stmt = select(TeacherApplication).join(User, User.id == TeacherApplication.user_id).where(
        TeacherApplication.status == status, User.is_active.is_(True), audience(admin))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    # Waiting: longest wait first. Decided: newest decision first.
    order = TeacherApplication.created_at if status == Status.pending else TeacherApplication.decided_at.desc()
    rows = db.scalars(stmt.options(joinedload(TeacherApplication.user)).order_by(order, TeacherApplication.id).limit(limit).offset(offset)).all()
    return TeacherApplicationPage(items=[_admin_out(db, a) for a in rows], total=total)


def _to_decide(db, application_id: uuid.UUID) -> TeacherApplication:
    a = db.get(TeacherApplication, application_id, with_for_update=True)  # two admins at once: the second gets the 409
    if not a or a.user.is_guest:
        raise ApiError(404, "application_not_found", "Application not found.")
    if a.status != Status.pending:
        raise ApiError(409, "already_decided", "This application was already decided or withdrawn. Refresh the page.")
    return a


def _decide(a: TeacherApplication, admin: User, status: Status, note: str) -> None:
    a.status, a.decision_note, a.decided_by, a.decided_at, a.code_hash = status, note, admin.id, datetime.now(UTC), None


@admin_router.post("/{application_id}/approve", response_model=TeacherApplicationAdminOut)
def approve(application_id: uuid.UUID, body: ApproveIn, request: Request, tasks: BackgroundTasks, admin: AdminUser, db: DbSession):
    a = _to_decide(db, application_id)
    u = a.user
    if not u.is_active:
        raise ApiError(409, "account_disabled", "This account is deactivated. Reactivate it in Users first.")
    if reason := svc.blocked(u):  # their profile or role changed after they applied
        raise ApiError(409, "cannot_approve", f"This account can't be a teacher account. They would see: {reason}")
    institution = svc.vouched_by(db, u)
    if "vouched" in body.checks and not institution:
        raise ApiError(422, "not_vouched", "No verified institution has this person as staff.", details=[{"field": "checks", "message": "Pick a check you made"}])
    a.checks = [*(["work_email"] if a.work_email_verified_at else []), *dict.fromkeys(body.checks)]
    _decide(a, admin, Status.approved, body.note)
    if u.role != Role.teacher:
        svc.set_role(db, u, Role.teacher)
        u.token_version += 1  # every open page still belongs to a student account
    u.teacher_profile.is_verified, u.teacher_profile.institution, u.teacher_profile.expertise = True, a.institution, list(a.subjects)
    notify(db, u.id, "Your teacher account is verified", "You can now see student progress, write courses and review projects.", link="/dashboard")
    _audit(db, request, admin, "teacher_application.approve", a, {"checks": a.checks, "institution": a.institution, "vouched_by": institution})
    db.commit()
    tasks.add_task(mailer.send, teacher_decision_mail(u, True))
    return _admin_out(db, a)


@admin_router.post("/{application_id}/reject", response_model=TeacherApplicationAdminOut)
def reject(application_id: uuid.UUID, body: RejectIn, request: Request, tasks: BackgroundTasks, admin: AdminUser, db: DbSession):
    a = _to_decide(db, application_id)
    _decide(a, admin, Status.rejected, body.reason)
    notify(db, a.user_id, "Your teacher application needs a change", body.reason, link="/teach")
    _audit(db, request, admin, "teacher_application.reject", a, {"institution": a.institution})
    db.commit()
    tasks.add_task(mailer.send, teacher_decision_mail(a.user, False, body.reason))
    return _admin_out(db, a)
