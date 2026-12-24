"""Business & Revenue phase 3: institutional licensing, the institution portal, bulk enrolment and partners.

- `/institution/*`: any signed-in user (their membership and invites), and the portal for institution teachers
  and admins. IccheGhuri admins can open any institution's portal with `?institution_id=`.
- `/admin/institutions`, `/admin/licenses`, `/admin/partners`: IccheGhuri admins only. Every write is audited.

The portal shows academic progress for the institution's own students only. It never reads MindCare, planner
tasks or student email addresses.
"""

import csv
import html as htmllib
import io
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.deps import AdminUser, CurrentUser, DbSession, StudentUser, TeacherUser
from app.core.errors import ApiError
from app.core.rate_limit import client_ip, rate_limit
from app.models import (
    AuditLog,
    Course,
    Institution,
    InstitutionAssignment,
    InstitutionInvite,
    InstitutionLicense,
    InstitutionMember,
    Partner,
    Role,
    ScholarshipGrant,
    Subscription,
    User,
)
from app.models.enums import InstitutionStatus, InviteStatus, MemberRole, SubscriptionStatus
from app.schemas.institution import (
    AcceptInviteIn,
    AddAdminIn,
    AssignmentIn,
    AssignmentOut,
    BulkInviteIn,
    BulkInviteOut,
    InstitutionAdminOut,
    InstitutionDetailOut,
    InstitutionIn,
    InstitutionMeOut,
    InstitutionSummary,
    InstitutionUpdate,
    InviteOut,
    JoinIn,
    LicenseIn,
    LicenseInvoiceOut,
    LicenseOut,
    LicensePaymentIn,
    LicenseUpdate,
    MembershipOut,
    PartnerIn,
    PartnerOut,
    PartnerUpdate,
    PendingInvite,
    PortalMembersOut,
    PortalOverviewOut,
    PortalStudentRow,
    RenewIn,
    StaffMember,
    StudentAssignmentOut,
)
from app.schemas.phase5 import StudentDetail
from app.services import billing
from app.services import institutions as svc
from app.services.billing import aware
from app.services.email import Mail, send_many
from app.services.staff_dashboard import _student_rows, escape_like, student_detail

router = APIRouter(prefix="/institution", tags=["institution"])
admin_router = APIRouter(prefix="/admin", tags=["admin-institutions"])


def _audit(db, request: Request, actor: User, action: str, target_type: str, target_id, details: dict | None = None) -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target_type=target_type, target_id=str(target_id),
                    details=details or {}, ip=client_ip(request)))


# ---------- shapes ----------


def summary(i: Institution) -> InstitutionSummary:
    return InstitutionSummary(id=str(i.id), name=i.name, kind=i.kind, district=i.district, status=i.status)


def license_out(db, lic: InstitutionLicense, used: int | None = None) -> LicenseOut:
    today = svc.today()
    return LicenseOut(
        id=str(lic.id), institution_id=str(lic.institution_id), institution_name=lic.institution.name,
        plan_slug=lic.plan.slug, plan_name=lic.plan.name, seats=lic.seats,
        seats_used=svc.seats_used(db, lic.institution_id) if used is None else used, amount=lic.amount, currency=lic.currency,
        starts_on=lic.starts_on, ends_on=lic.ends_on, days_left=(lic.ends_on - today).days, state=svc.license_state(lic, today),
        contract_ref=lic.contract_ref, note=lic.note, paid_at=aware(lic.paid_at), payment_method=lic.payment_method,
        payment_ref=lic.payment_ref, invoice_number=lic.invoice_number,
        renewed_from_id=str(lic.renewed_from_id) if lic.renewed_from_id else None, created_at=aware(lic.created_at),
    )


def _counts(db, ids: list[uuid.UUID]) -> tuple[dict, dict, dict]:
    if not ids:
        return {}, {}, {}
    students, staff = {}, {}
    for iid, role, n in db.execute(select(InstitutionMember.institution_id, InstitutionMember.role, func.count())
                                   .where(InstitutionMember.institution_id.in_(ids))
                                   .group_by(InstitutionMember.institution_id, InstitutionMember.role)):
        target = students if role == MemberRole.student else staff
        target[iid] = target.get(iid, 0) + n
    invites = dict(db.execute(select(InstitutionInvite.institution_id, func.count()).where(
        InstitutionInvite.institution_id.in_(ids), InstitutionInvite.status == InviteStatus.pending)
        .group_by(InstitutionInvite.institution_id)).all())
    return students, staff, invites


def admin_out(db, i: Institution, counts: tuple[dict, dict, dict] | None = None, licenses: dict | None = None) -> dict:
    students, staff, invites = counts or _counts(db, [i.id])
    lic = svc.active_license(db, i.id) if licenses is None else licenses.get(i.id)
    return dict(
        **summary(i).model_dump(), website=i.website, contact_name=i.contact_name, contact_email=i.contact_email,
        contact_phone=i.contact_phone, notes=i.notes, verified_at=aware(i.verified_at), join_code=i.join_code,
        students=students.get(i.id, 0), staff=staff.get(i.id, 0), pending_invites=invites.get(i.id, 0),
        license=license_out(db, lic, students.get(i.id, 0)) if lic else None, created_at=aware(i.created_at),
    )


def staff_members(db, institution_id: uuid.UUID) -> list[StaffMember]:
    rows = db.execute(select(InstitutionMember, User).join(User, User.id == InstitutionMember.user_id).where(
        InstitutionMember.institution_id == institution_id, InstitutionMember.role != MemberRole.student)
        .order_by(InstitutionMember.role, User.full_name)).all()
    return [StaffMember(user_id=str(u.id), full_name=u.full_name, email=u.email, role=m.role, joined_at=aware(m.created_at))
            for m, u in rows]


def detail_out(db, i: Institution) -> InstitutionDetailOut:
    lics = db.scalars(select(InstitutionLicense).where(InstitutionLicense.institution_id == i.id)
                      .order_by(InstitutionLicense.starts_on.desc())).all()
    used = svc.seats_used(db, i.id)
    return InstitutionDetailOut(**admin_out(db, i), licenses=[license_out(db, x, used) for x in lics],
                                staff_members=staff_members(db, i.id))


# ---------- membership (any signed-in user) ----------


@router.get("/me", response_model=InstitutionMeOut)
def me(user: CurrentUser, db: DbSession):
    m = svc.membership(db, user.id)
    membership = None
    if m:
        lic = svc.active_license(db, m.institution_id) if m.institution.status == InstitutionStatus.verified else None
        assignments = []
        if m.role == MemberRole.student:
            assignments = [StudentAssignmentOut(id=a["id"], course_title=a["course_title"], course_slug=a["course_slug"],
                                                note=a["note"], due_on=a["due_on"], completed=user.id in a["done_by"])
                           for a in svc.assignment_progress(db, m.institution_id, [user.id])]
        membership = MembershipOut(institution=summary(m.institution), role=m.role, joined_at=aware(m.created_at),
                                   plan_name=lic.plan.name if lic and m.role == MemberRole.student else None,
                                   license_ends_on=lic.ends_on if lic else None, assignments=assignments)
    invites = db.scalars(select(InstitutionInvite).where(InstitutionInvite.email == user.email.lower(),
                                                         InstitutionInvite.status == InviteStatus.pending)
                         .order_by(InstitutionInvite.created_at.desc())).all() if not user.is_guest else []
    return InstitutionMeOut(
        membership=membership,
        invites=[InviteOut(id=str(x.id), institution=summary(x.institution), role=x.role, created_at=aware(x.created_at))
                 for x in invites if x.institution.status == InstitutionStatus.verified],
        can_manage=bool(m and m.role != MemberRole.student and user.role == Role.teacher
                        and m.institution.status == InstitutionStatus.verified),
    )


@router.post("/join", response_model=InstitutionMeOut, dependencies=[Depends(rate_limit("institution-join", 10, 60))])
def join(body: JoinIn, request: Request, user: StudentUser, db: DbSession):
    m = svc.join_with_code(db, user, body.code)
    _audit(db, request, user, "institution.join", "institution", m.institution_id, {"via": "code"})
    db.commit()
    return me(user, db)


def _invite(db, user: User, invite_id: uuid.UUID) -> InstitutionInvite:
    inv = db.get(InstitutionInvite, invite_id)
    if not inv or inv.email != user.email.lower():
        raise ApiError(404, "invite_not_found", "Invite not found.")
    return inv


@router.post("/invites/{invite_id}/accept", response_model=InstitutionMeOut)
def accept(invite_id: uuid.UUID, request: Request, user: CurrentUser, db: DbSession, body: AcceptInviteIn | None = None):
    was = user.role
    inv = svc.respond_invite(db, user, _invite(db, user, invite_id), True, bool(body and body.become_teacher))
    _audit(db, request, user, "institution.join", "institution", inv.institution_id,
           {"via": "invite", "role": inv.role.value, **({"account": [was.value, user.role.value]} if user.role != was else {})})
    db.commit()
    return me(user, db)


@router.post("/invites/{invite_id}/decline", response_model=InstitutionMeOut)
def decline(invite_id: uuid.UUID, user: CurrentUser, db: DbSession):
    svc.respond_invite(db, user, _invite(db, user, invite_id), False)
    return me(user, db)


@router.post("/leave", response_model=InstitutionMeOut)
def leave(request: Request, user: CurrentUser, db: DbSession):
    m = svc.membership(db, user.id)
    if not m:
        raise ApiError(404, "not_a_member", "You're not a member of an institution.")
    _audit(db, request, user, "institution.leave", "institution", m.institution_id)
    svc.leave(db, m)
    return me(user, db)


# ---------- portal (institution staff) ----------


def _portal(db, user: User, institution_id: uuid.UUID | None, *, admin_only: bool = False) -> tuple[Institution, str]:
    if user.role == Role.admin and not user.is_guest:  # the shared guest admin never opens a real institution
        inst = db.get(Institution, institution_id) if institution_id else None
        if not inst:
            raise ApiError(404, "institution_not_found", "Pick an institution.")
        return inst, "platform_admin"
    m = svc.membership(db, user.id)
    if not m or m.role == MemberRole.student or (institution_id and institution_id != m.institution_id):
        raise ApiError(403, "not_institution_staff", "Only your institution's teachers and admins can open this.")
    if m.institution.status != InstitutionStatus.verified:
        raise ApiError(403, "institution_not_verified", "IccheGhuri hasn't verified your institution yet.")
    if admin_only and m.role != MemberRole.admin:
        raise ApiError(403, "institution_admin_only", "Only your institution's admins can do this.")
    return m.institution, m.role.value


InstitutionId = Query(default=None)


def _cell(v: str | None) -> str:
    """Names are typed by students, and spreadsheets run cells that start with these characters as formulas."""
    v = v or ""
    return f"'{v}" if v.lstrip().startswith(("=", "+", "-", "@")) or v.startswith(("\t", "\r")) else v


def _assignment_out(a: dict) -> AssignmentOut:
    return AssignmentOut(**{k: v for k, v in a.items() if k != "done_by"})


@router.get("/portal", response_model=PortalOverviewOut)
def portal(staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, role = _portal(db, staff, institution_id)
    lics = db.scalars(select(InstitutionLicense).where(InstitutionLicense.institution_id == inst.id)
                      .order_by(InstitutionLicense.starts_on.desc())).all()
    used = svc.seats_used(db, inst.id)
    current = svc.active_license(db, inst.id)
    see_money = role in ("admin", "platform_admin")
    return PortalOverviewOut(
        institution=summary(inst), my_role=role, join_code=inst.join_code,
        license=license_out(db, current, used) if current else None,
        licenses=[license_out(db, x, used) for x in lics] if see_money else [],
        assignments=[_assignment_out(a) for a in svc.assignment_progress(db, inst.id)],
        **svc.analytics(db, inst.id),
    )


def _portal_rows(db, inst: Institution) -> list[PortalStudentRow]:
    users = svc.students(db, inst.id)
    rows = _student_rows(db, users)
    done: dict[uuid.UUID, int] = {}
    for a in svc.assignment_progress(db, inst.id, [u.id for u in users]):
        for uid in a["done_by"]:
            done[uid] = done.get(uid, 0) + 1
    return [PortalStudentRow(**r.model_dump(), class_or_year=u.student_profile.class_or_year if u.student_profile else None,
                             assignments_done=done.get(u.id, 0)) for u, r in zip(users, rows, strict=True)]


@router.get("/portal/students", response_model=list[PortalStudentRow])
def portal_students(staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    return _portal_rows(db, inst)


@router.get("/portal/students.csv")
def portal_students_csv(staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Name", "Class or year", "Level", "Lessons completed", "Courses completed", "Average assessment %",
                "Projects submitted", "Assigned courses completed", "Last active"])
    for r in _portal_rows(db, inst):
        w.writerow([_cell(r.full_name), _cell(r.class_or_year), r.education_level or "", r.lessons_completed, r.courses_completed,
                    "" if r.avg_assessment is None else r.avg_assessment, r.projects_submitted, r.assignments_done,
                    r.last_active.date().isoformat() if r.last_active else ""])
    name = "".join(c if c.isalnum() else "-" for c in inst.name.lower()).strip("-")[:40] or "institution"
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}-students-{svc.today()}.csv"'})


@router.get("/portal/students/{student_id}", response_model=StudentDetail)
def portal_student(student_id: uuid.UUID, staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    m = db.scalar(select(InstitutionMember).where(InstitutionMember.user_id == student_id, InstitutionMember.institution_id == inst.id,
                                                  InstitutionMember.role == MemberRole.student))
    u = db.get(User, student_id) if m else None
    if not u:
        raise ApiError(404, "student_not_found", "This student isn't in your institution.")
    return student_detail(db, u)


@router.get("/portal/members", response_model=PortalMembersOut)
def portal_members(staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    invites = db.scalars(select(InstitutionInvite).where(InstitutionInvite.institution_id == inst.id,
                                                         InstitutionInvite.status == InviteStatus.pending)
                         .order_by(InstitutionInvite.created_at.desc()).limit(1000)).all()
    return PortalMembersOut(
        staff=staff_members(db, inst.id),
        invites=[PendingInvite(id=str(x.id), email=x.email, role=x.role, status=x.status, created_at=aware(x.created_at)) for x in invites],
    )


def _invite_mail(inst: Institution, inviter: User, email: str, role: MemberRole) -> Mail:
    staff = role != MemberRole.student
    url = f"{get_settings().web_app_url.rstrip('/')}/{'teach' if staff else 'institution'}"
    who = "a teacher" if staff else "a student"
    about = ("Accepting makes yours a teacher account, for adults who work there. You'll see the course progress and assessment scores of the "
             "institution's students. You can leave at any time.") if staff else (
             "Your institution's teachers will see your course progress and assessment scores. They never see your "
             "MindCare entries, study planner or email address. You can leave at any time.")
    text = (f"{inviter.full_name} invited you to join {inst.name} on IccheGhuri as {who}.\n\n"
            f"Sign in (or create a free account) with this email address, then open {url} to accept.\n\n{about}")
    html = (f"<p>{htmllib.escape(inviter.full_name)} invited you to join <strong>{htmllib.escape(inst.name)}</strong> on IccheGhuri as {who}.</p>"
            f'<p>Sign in (or create a free account) with this email address, then <a href="{url}">open your invites</a> to accept.</p>'
            f"<p>{htmllib.escape(about)}</p>")
    return Mail(to=email, subject=f"{inst.name} invited you to IccheGhuri", text=text, html=html)


@router.post("/portal/invites", response_model=BulkInviteOut, dependencies=[Depends(rate_limit("institution-invite", 20, 60))])
def bulk_invite(body: BulkInviteIn, request: Request, staff: TeacherUser, db: DbSession, tasks: BackgroundTasks,
                institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id, admin_only=True)
    emails = svc.split_emails([body.emails])
    if not emails:
        raise ApiError(422, "no_emails", "Add at least one email address.", details=[{"field": "emails", "message": "Add at least one email"}])
    if len(emails) > 1000:
        raise ApiError(422, "too_many_emails", "Invite at most 1,000 people at a time.",
                       details=[{"field": "emails", "message": "At most 1,000 at a time"}])
    out = svc.bulk_invite(db, inst, emails, body.role, staff)
    _audit(db, request, staff, "institution.invite", "institution", inst.id, {"role": body.role.value, "count": len(out["invited"])})
    db.commit()
    tasks.add_task(send_many, [_invite_mail(inst, staff, email, body.role) for email in out["invited"]])
    lic = svc.active_license(db, inst.id)
    return BulkInviteOut(**out, seats_left=max(0, lic.seats - svc.seats_used(db, inst.id)) if lic else None)


@router.post("/portal/invites/{invite_id}/revoke", response_model=PendingInvite)
def revoke_invite(invite_id: uuid.UUID, request: Request, staff: TeacherUser, db: DbSession,
                  institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id, admin_only=True)
    inv = db.get(InstitutionInvite, invite_id)
    if not inv or inv.institution_id != inst.id:
        raise ApiError(404, "invite_not_found", "Invite not found.")
    if inv.status == InviteStatus.pending:
        inv.status, inv.responded_at = InviteStatus.revoked, datetime.now(UTC)
        _audit(db, request, staff, "institution.invite_revoke", "institution", inst.id, {"invite": str(inv.id)})
        db.commit()
    return PendingInvite(id=str(inv.id), email=inv.email, role=inv.role, status=inv.status, created_at=aware(inv.created_at))


@router.delete("/portal/members/{user_id}", status_code=204, response_class=Response)
def remove_member(user_id: uuid.UUID, request: Request, staff: TeacherUser, db: DbSession,
                  institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id, admin_only=True)
    m = db.scalar(select(InstitutionMember).where(InstitutionMember.user_id == user_id, InstitutionMember.institution_id == inst.id))
    if not m:
        raise ApiError(404, "member_not_found", "This person isn't a member.")
    if m.role == MemberRole.admin and len(svc.institution_admin_ids(db, inst.id)) <= 1:
        raise ApiError(409, "last_admin", "An institution needs at least one admin.")
    _audit(db, request, staff, "institution.remove_member", "user", user_id, {"institution": str(inst.id), "role": m.role.value})
    db.delete(m)
    db.commit()
    return Response(status_code=204)


@router.post("/portal/join-code", response_model=PortalOverviewOut)
def regenerate_code(request: Request, staff: TeacherUser, db: DbSession, institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id, admin_only=True)
    inst.join_code = svc.new_join_code(db)
    _audit(db, request, staff, "institution.join_code", "institution", inst.id)
    db.commit()
    return portal(staff, db, inst.id if staff.role == Role.admin else None)


@router.post("/portal/assignments", response_model=AssignmentOut, status_code=201)
def add_assignment(body: AssignmentIn, request: Request, staff: TeacherUser, db: DbSession,
                   institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    try:
        course = db.get(Course, uuid.UUID(body.course_id))
    except ValueError:
        course = None
    if not course or not course.is_published:
        raise ApiError(404, "course_not_found", "Pick a published course.", details=[{"field": "course_id", "message": "Pick a published course"}])
    if db.scalar(select(InstitutionAssignment.id).where(InstitutionAssignment.institution_id == inst.id,
                                                        InstitutionAssignment.course_id == course.id)):
        raise ApiError(409, "already_assigned", "This course is already assigned.")
    if body.due_on and body.due_on < svc.today():
        raise ApiError(422, "due_in_past", "The due date has already passed.", details=[{"field": "due_on", "message": "Pick today or later"}])
    a = InstitutionAssignment(institution_id=inst.id, course_id=course.id, note=body.note or None, due_on=body.due_on, created_by=staff.id)
    db.add(a)
    db.flush()
    from app.services.notify import notify

    due = f" Due {body.due_on:%d %b %Y}." if body.due_on else ""
    for uid in svc.student_ids(db, inst.id):
        notify(db, uid, f"New course from {inst.name}", f"{course.title}.{due}", link=f"/learn/{course.slug}")
    _audit(db, request, staff, "institution.assign", "course", course.id, {"institution": str(inst.id)})
    db.commit()
    return _assignment_out(next(x for x in svc.assignment_progress(db, inst.id) if x["id"] == str(a.id)))


@router.delete("/portal/assignments/{assignment_id}", status_code=204, response_class=Response)
def remove_assignment(assignment_id: uuid.UUID, request: Request, staff: TeacherUser, db: DbSession,
                      institution_id: uuid.UUID | None = InstitutionId):
    inst, _ = _portal(db, staff, institution_id)
    a = db.get(InstitutionAssignment, assignment_id)
    if not a or a.institution_id != inst.id:
        raise ApiError(404, "assignment_not_found", "Assignment not found.")
    _audit(db, request, staff, "institution.unassign", "course", a.course_id, {"institution": str(inst.id)})
    db.delete(a)
    db.commit()
    return Response(status_code=204)


@router.get("/licenses/{license_id}/invoice", response_model=LicenseInvoiceOut)
def license_invoice(license_id: uuid.UUID, user: CurrentUser, db: DbSession):
    lic = db.get(InstitutionLicense, license_id)
    allowed = lic and ((user.role == Role.admin and not user.is_guest) or (
        (m := svc.membership(db, user.id)) and m.institution_id == lic.institution_id and m.role == MemberRole.admin))
    if not allowed:
        raise ApiError(404, "invoice_not_found", "Invoice not found.")
    if not lic.invoice_number:
        raise ApiError(409, "not_paid", "The invoice is issued once the payment is recorded.")
    inst = lic.institution
    return LicenseInvoiceOut(license=license_out(db, lic), institution=summary(inst), billed_to=inst.contact_name or inst.name,
                             billed_email=inst.contact_email)


# ---------- admin: institutions ----------


def _institution(db, institution_id: uuid.UUID) -> Institution:
    i = db.get(Institution, institution_id)
    if not i:
        raise ApiError(404, "institution_not_found", "Institution not found.")
    return i


def _set_status(db, i: Institution, status: InstitutionStatus) -> None:
    i.status = status
    if status == InstitutionStatus.verified:
        i.verified_at = i.verified_at or datetime.now(UTC)
        i.join_code = i.join_code or svc.new_join_code(db)


@admin_router.get("/institutions", response_model=list[InstitutionAdminOut])
def list_institutions(admin: AdminUser, db: DbSession, q: str | None = Query(default=None, max_length=100),
                      status: InstitutionStatus | None = Query(default=None)):
    stmt = select(Institution).order_by(Institution.name)
    if q and q.strip():
        stmt = stmt.where(Institution.name.ilike(f"%{escape_like(q.strip())}%", escape="\\"))
    if status:
        stmt = stmt.where(Institution.status == status)
    rows = db.scalars(stmt.limit(500)).all()
    ids = [i.id for i in rows]
    counts, licenses = _counts(db, ids), svc.active_licenses(db, ids)
    return [InstitutionAdminOut(**admin_out(db, i, counts, licenses)) for i in rows]


@admin_router.post("/institutions", response_model=InstitutionDetailOut, status_code=201)
def create_institution(body: InstitutionIn, request: Request, admin: AdminUser, db: DbSession):
    data = body.model_dump(exclude={"status"})
    i = Institution(**data, created_by=admin.id)
    db.add(i)
    db.flush()
    _set_status(db, i, body.status)
    _audit(db, request, admin, "institution.create", "institution", i.id, {"name": i.name, "status": i.status.value})
    db.commit()
    return detail_out(db, i)


@admin_router.get("/institutions/{institution_id}", response_model=InstitutionDetailOut)
def get_institution(institution_id: uuid.UUID, admin: AdminUser, db: DbSession):
    return detail_out(db, _institution(db, institution_id))


@admin_router.patch("/institutions/{institution_id}", response_model=InstitutionDetailOut)
def update_institution(institution_id: uuid.UUID, body: InstitutionUpdate, request: Request, admin: AdminUser, db: DbSession):
    i = _institution(db, institution_id)
    data = body.model_dump(exclude_unset=True)
    status = data.pop("status", None)
    for k, v in data.items():
        if v is None and k in ("name", "kind"):
            continue
        setattr(i, k, v)
    if status and status != i.status:
        _set_status(db, i, status)
    _audit(db, request, admin, "institution.update", "institution", i.id, {"fields": sorted(body.model_dump(exclude_unset=True))})
    db.commit()
    return detail_out(db, i)


@admin_router.post("/institutions/{institution_id}/staff", response_model=InstitutionDetailOut)
def add_staff(institution_id: uuid.UUID, body: AddAdminIn, request: Request, admin: AdminUser, db: DbSession):
    i = _institution(db, institution_id)
    u = db.scalar(select(User).where(func.lower(User.email) == body.email))
    if not u:
        raise ApiError(404, "user_not_found", "No account uses that email.", details=[{"field": "email", "message": "No account uses this email"}])
    if u.role != Role.teacher:
        raise ApiError(409, "not_a_teacher_account", "Institution staff need a teacher account. Change the role in Users first.",
                       details=[{"field": "email", "message": "This is not a teacher account"}])
    m = svc.membership(db, u.id)
    if m and m.institution_id == i.id:
        m.role = MemberRole(body.role)
    elif m:
        raise ApiError(409, "member_elsewhere", f"This teacher belongs to {m.institution.name}.")
    else:
        db.add(InstitutionMember(institution_id=i.id, user_id=u.id, role=MemberRole(body.role), added_by=admin.id))
        from app.services.notify import notify

        notify(db, u.id, f"You're now {'an admin' if body.role == 'admin' else 'a teacher'} at {i.name}",
               "Open the institution portal to see your students and licence.", link="/institution")
    _audit(db, request, admin, "institution.add_staff", "user", u.id, {"institution": str(i.id), "role": body.role})
    db.commit()
    return detail_out(db, i)


# ---------- admin: licences ----------


def _license(db, license_id: uuid.UUID) -> InstitutionLicense:
    lic = db.get(InstitutionLicense, license_id)
    if not lic:
        raise ApiError(404, "license_not_found", "Licence not found.")
    return lic


@admin_router.post("/institutions/{institution_id}/licenses", response_model=LicenseOut, status_code=201)
def create_license(institution_id: uuid.UUID, body: LicenseIn, request: Request, admin: AdminUser, db: DbSession):
    i = _institution(db, institution_id)
    plan = billing.plan_by_slug(db, body.plan_slug)
    if not plan or plan.slug == billing.FREE_SLUG:
        raise ApiError(404, "plan_not_found", "Pick a paid plan.", details=[{"field": "plan_slug", "message": "Pick a paid plan"}])
    svc.check_no_overlap(db, i.id, body.starts_on, body.ends_on)
    lic = InstitutionLicense(institution_id=i.id, plan_id=plan.id, seats=body.seats, amount=body.amount, starts_on=body.starts_on,
                             ends_on=body.ends_on, contract_ref=body.contract_ref or None, note=body.note or None, created_by=admin.id)
    db.add(lic)
    db.flush()
    _audit(db, request, admin, "license.create", "institution", i.id,
           {"license": str(lic.id), "seats": lic.seats, "amount": lic.amount, "plan": plan.slug})
    db.commit()
    return license_out(db, lic)


@admin_router.patch("/licenses/{license_id}", response_model=LicenseOut)
def update_license(license_id: uuid.UUID, body: LicenseUpdate, request: Request, admin: AdminUser, db: DbSession):
    lic = _license(db, license_id)
    data = body.model_dump(exclude_unset=True)
    if "amount" in data and lic.paid_at and data["amount"] != lic.amount:
        raise ApiError(409, "already_paid", "The amount of a paid licence can't change.")
    if data.get("ends_on") and data["ends_on"] < lic.starts_on:
        raise ApiError(422, "invalid_dates", "The licence must end on or after its start date.",
                       details=[{"field": "ends_on", "message": "Must be on or after the start date"}])
    if data.get("ends_on") and data["ends_on"] > lic.ends_on and not lic.canceled_at:
        svc.check_no_overlap(db, lic.institution_id, lic.starts_on, data["ends_on"], ignore=lic.id)
    for k, v in data.items():
        if v is not None or k in ("contract_ref", "note"):
            setattr(lic, k, v)
    _audit(db, request, admin, "license.update", "institution", lic.institution_id, {"license": str(lic.id), "fields": sorted(data)})
    db.commit()
    return license_out(db, lic)


@admin_router.post("/licenses/{license_id}/payment", response_model=LicenseOut)
def license_payment(license_id: uuid.UUID, body: LicensePaymentIn, request: Request, admin: AdminUser, db: DbSession):
    lic = _license(db, license_id)
    _audit(db, request, admin, "license.payment", "institution", lic.institution_id,
           {"license": str(lic.id), "amount": lic.amount, "method": body.method})
    svc.record_payment(db, lic, body.method, body.reference, body.paid_on)
    return license_out(db, lic)


@admin_router.post("/licenses/{license_id}/renew", response_model=LicenseOut, status_code=201)
def renew_license(license_id: uuid.UUID, body: RenewIn, request: Request, admin: AdminUser, db: DbSession):
    lic = _license(db, license_id)
    if lic.canceled_at:
        raise ApiError(409, "license_canceled", "This licence was canceled.")
    new = svc.renew(db, lic, body.months, body.seats, body.amount, admin)
    _audit(db, request, admin, "license.renew", "institution", lic.institution_id, {"from": str(lic.id), "license": str(new.id)})
    db.commit()
    return license_out(db, new)


@admin_router.post("/licenses/{license_id}/cancel", response_model=LicenseOut)
def cancel_license(license_id: uuid.UUID, request: Request, admin: AdminUser, db: DbSession):
    lic = _license(db, license_id)
    if not lic.canceled_at:
        lic.canceled_at = datetime.now(UTC)
        _audit(db, request, admin, "license.cancel", "institution", lic.institution_id, {"license": str(lic.id)})
        db.commit()
    return license_out(db, lic)


# ---------- admin: partners ----------


def partner_out(db, p: Partner) -> PartnerOut:
    now = datetime.now(UTC)
    grants = db.execute(select(ScholarshipGrant, Subscription).outerjoin(Subscription, Subscription.id == ScholarshipGrant.subscription_id)
                        .where(ScholarshipGrant.partner_id == p.id)).all()
    active = sum(1 for g, s in grants if not g.revoked_at and s and s.status == SubscriptionStatus.active
                 and aware(s.current_period_end) > now)
    inst = db.get(Institution, p.institution_id) if p.institution_id else None
    return PartnerOut(
        id=str(p.id), name=p.name, kind=p.kind, status=p.status, contact_name=p.contact_name, contact_email=p.contact_email,
        website=p.website, agreement_start=p.agreement_start, agreement_end=p.agreement_end, committed_amount=p.committed_amount,
        notes=p.notes, institution_id=str(p.institution_id) if p.institution_id else None, institution_name=inst.name if inst else None,
        scholarships=len(grants), scholarships_active=active, created_at=aware(p.created_at),
    )


def _institution_ref(db, raw: str | None) -> uuid.UUID | None:
    if not raw:
        return None
    try:
        return _institution(db, uuid.UUID(raw)).id
    except ValueError:
        raise ApiError(422, "invalid_institution", "Pick an institution from the list.",
                       details=[{"field": "institution_id", "message": "Pick an institution"}])


@admin_router.get("/partners", response_model=list[PartnerOut])
def list_partners(admin: AdminUser, db: DbSession):
    return [partner_out(db, p) for p in db.scalars(select(Partner).order_by(Partner.status, Partner.name).limit(500))]


@admin_router.post("/partners", response_model=PartnerOut, status_code=201)
def create_partner(body: PartnerIn, request: Request, admin: AdminUser, db: DbSession):
    data = body.model_dump()
    data["institution_id"] = _institution_ref(db, data.pop("institution_id"))
    p = Partner(**data, created_by=admin.id)
    db.add(p)
    db.flush()
    _audit(db, request, admin, "partner.create", "partner", p.id, {"name": p.name, "kind": p.kind.value})
    db.commit()
    return partner_out(db, p)


@admin_router.patch("/partners/{partner_id}", response_model=PartnerOut)
def update_partner(partner_id: uuid.UUID, body: PartnerUpdate, request: Request, admin: AdminUser, db: DbSession):
    p = db.get(Partner, partner_id)
    if not p:
        raise ApiError(404, "partner_not_found", "Partner not found.")
    data = body.model_dump(exclude_unset=True)
    if "institution_id" in data:
        data["institution_id"] = _institution_ref(db, data["institution_id"])
    for k, v in data.items():
        if v is None and k in ("name", "kind", "status", "committed_amount"):
            continue
        setattr(p, k, v)
    if p.agreement_start and p.agreement_end and p.agreement_end < p.agreement_start:
        raise ApiError(422, "invalid_dates", "The agreement must end after it starts.",
                       details=[{"field": "agreement_end", "message": "Must be after the start"}])
    _audit(db, request, admin, "partner.update", "partner", p.id, {"fields": sorted(data)})
    db.commit()
    return partner_out(db, p)


@admin_router.delete("/partners/{partner_id}", status_code=204, response_class=Response)
def delete_partner(partner_id: uuid.UUID, request: Request, admin: AdminUser, db: DbSession):
    p = db.get(Partner, partner_id)
    if not p:
        raise ApiError(404, "partner_not_found", "Partner not found.")
    _audit(db, request, admin, "partner.delete", "partner", p.id, {"name": p.name})
    db.delete(p)
    db.commit()
    return Response(status_code=204)
