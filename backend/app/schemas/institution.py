from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.models.enums import InstitutionKind, InstitutionStatus, InviteStatus, MemberRole, PartnerKind, PartnerStatus
from app.schemas.phase5 import DayCount, StudentRow

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Url = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300, pattern=r"^https?://\S+$")]
# A lookup or a contact field, so no deliverability rules (demo accounts use a reserved domain).
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=40, pattern=r"^[0-9+()\-\s]*$")]

LicenseState = Literal["scheduled", "active", "expired", "canceled"]


# ---------- institutions ----------


class InstitutionIn(BaseModel):
    name: Name
    kind: InstitutionKind = InstitutionKind.school
    district: Short | None = None
    website: Url | None = None
    contact_name: Short | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    status: InstitutionStatus = InstitutionStatus.pending


class InstitutionUpdate(BaseModel):
    name: Name | None = None
    kind: InstitutionKind | None = None
    district: Short | None = None
    website: Url | None = None
    contact_name: Short | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    status: InstitutionStatus | None = None


class LicenseOut(BaseModel):
    id: str
    institution_id: str
    institution_name: str
    plan_slug: str
    plan_name: str
    seats: int
    seats_used: int
    amount: int
    currency: str
    starts_on: date
    ends_on: date
    days_left: int  # until the end, from today; negative once over
    state: LicenseState
    contract_ref: str | None
    note: str | None
    paid_at: datetime | None
    payment_method: str | None
    payment_ref: str | None
    invoice_number: str | None
    renewed_from_id: str | None
    created_at: datetime


class InstitutionSummary(BaseModel):
    id: str
    name: str
    kind: InstitutionKind
    district: str | None
    status: InstitutionStatus


class InstitutionAdminOut(InstitutionSummary):
    website: str | None
    contact_name: str | None
    contact_email: str | None
    contact_phone: str | None
    notes: str | None
    verified_at: datetime | None
    join_code: str | None
    students: int
    staff: int
    pending_invites: int
    license: LicenseOut | None  # the one running today
    created_at: datetime


class StaffMember(BaseModel):
    user_id: str
    full_name: str
    email: str | None  # staff only: never shown for students
    role: MemberRole
    joined_at: datetime


class InstitutionDetailOut(InstitutionAdminOut):
    licenses: list[LicenseOut]
    staff_members: list[StaffMember]


class AddAdminIn(BaseModel):
    email: Email
    role: Literal["admin", "teacher"] = "admin"


class LicenseIn(BaseModel):
    plan_slug: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)] = "institution"
    seats: Annotated[int, Field(ge=1, le=100_000)]
    amount: Annotated[int, Field(ge=0, le=100_000_000)]
    starts_on: date
    ends_on: date
    contract_ref: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    note: Note | None = None

    @model_validator(mode="after")
    def _dates(self):
        if self.ends_on < self.starts_on:
            raise ValueError("The licence must end on or after its start date.")
        if (self.ends_on - self.starts_on).days > 3 * 366:
            raise ValueError("A licence term can be at most three years.")
        return self


class LicenseUpdate(BaseModel):
    seats: Annotated[int, Field(ge=1, le=100_000)] | None = None
    amount: Annotated[int, Field(ge=0, le=100_000_000)] | None = None
    ends_on: date | None = None
    contract_ref: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    note: Note | None = None


class LicensePaymentIn(BaseModel):
    method: Literal["bank_transfer", "cheque", "bkash", "nagad", "cash", "test"]
    reference: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    paid_on: date | None = None


class RenewIn(BaseModel):
    months: Annotated[int, Field(ge=1, le=36)] = 12
    seats: Annotated[int, Field(ge=1, le=100_000)] | None = None
    amount: Annotated[int, Field(ge=0, le=100_000_000)] | None = None


class LicenseInvoiceOut(BaseModel):
    license: LicenseOut
    institution: InstitutionSummary
    billed_to: str | None
    billed_email: str | None


# ---------- membership (any user) ----------


class InviteOut(BaseModel):
    id: str
    institution: InstitutionSummary
    role: MemberRole
    created_at: datetime


class AssignmentOut(BaseModel):
    id: str
    course_id: str
    course_title: str
    course_slug: str
    lesson_count: int
    note: str | None
    due_on: date | None
    students: int
    started: int
    completed: int
    created_at: datetime


class StudentAssignmentOut(BaseModel):
    id: str
    course_title: str
    course_slug: str
    note: str | None
    due_on: date | None
    completed: bool


class MembershipOut(BaseModel):
    institution: InstitutionSummary
    role: MemberRole
    joined_at: datetime
    plan_name: str | None  # what the licence gives students, while it runs
    license_ends_on: date | None
    assignments: list[StudentAssignmentOut]


class InstitutionMeOut(BaseModel):
    membership: MembershipOut | None
    invites: list[InviteOut]
    can_manage: bool  # institution teacher/admin (portal access)


class AcceptInviteIn(BaseModel):
    become_teacher: bool = False  # a student account agrees to become a teacher account (staff invites only)


class JoinIn(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=4, max_length=20)]


# ---------- portal (institution staff) ----------


class PortalOverviewOut(BaseModel):
    institution: InstitutionSummary
    my_role: MemberRole | Literal["platform_admin"]
    join_code: str | None
    license: LicenseOut | None
    licenses: list[LicenseOut]
    students: int
    active_7d: int
    lessons_30d: int
    avg_assessment: int | None
    courses_completed: int
    daily_lessons: list[DayCount]
    assignments: list[AssignmentOut]


class PortalStudentRow(StudentRow):
    class_or_year: str | None
    assignments_done: int


class PendingInvite(BaseModel):
    id: str
    email: str
    role: MemberRole
    status: InviteStatus
    created_at: datetime


class PortalMembersOut(BaseModel):
    staff: list[StaffMember]
    invites: list[PendingInvite]


class BulkInviteIn(BaseModel):
    # Pasted text or one CSV column: split on commas, semicolons, spaces and new lines.
    emails: Annotated[str, StringConstraints(max_length=40_000)]
    role: MemberRole = MemberRole.student


class SkippedEmail(BaseModel):
    email: str
    reason: str


class BulkInviteOut(BaseModel):
    invited: list[str]
    skipped: list[SkippedEmail]
    seats_left: int | None


class AssignmentIn(BaseModel):
    course_id: str
    note: Note | None = None
    due_on: date | None = None


# ---------- partners ----------


class PartnerIn(BaseModel):
    name: Name
    kind: PartnerKind = PartnerKind.corporate
    status: PartnerStatus = PartnerStatus.prospect
    contact_name: Short | None = None
    contact_email: Email | None = None
    website: Url | None = None
    agreement_start: date | None = None
    agreement_end: date | None = None
    committed_amount: Annotated[int, Field(ge=0, le=1_000_000_000)] = 0
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    institution_id: str | None = None

    @model_validator(mode="after")
    def _dates(self):
        if self.agreement_start and self.agreement_end and self.agreement_end < self.agreement_start:
            raise ValueError("The agreement must end after it starts.")
        return self


class PartnerUpdate(BaseModel):
    name: Name | None = None
    kind: PartnerKind | None = None
    status: PartnerStatus | None = None
    contact_name: Short | None = None
    contact_email: Email | None = None
    website: Url | None = None
    agreement_start: date | None = None
    agreement_end: date | None = None
    committed_amount: Annotated[int, Field(ge=0, le=1_000_000_000)] | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    institution_id: str | None = None


class PartnerOut(BaseModel):
    id: str
    name: str
    kind: PartnerKind
    status: PartnerStatus
    contact_name: str | None
    contact_email: str | None
    website: str | None
    agreement_start: date | None
    agreement_end: date | None
    committed_amount: int
    notes: str | None
    institution_id: str | None
    institution_name: str | None
    scholarships: int  # granted under this partner
    scholarships_active: int
    created_at: datetime
