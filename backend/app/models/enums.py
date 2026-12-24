"""String enums stored as VARCHAR + CHECK constraint (portable across SQLite and Postgres)."""

from enum import StrEnum

from sqlalchemy import Enum as SAEnum


class Role(StrEnum):
    student = "student"
    teacher = "teacher"
    admin = "admin"


class EducationLevel(StrEnum):
    school = "school"
    college = "college"
    university = "university"


class Language(StrEnum):
    en = "en"
    bn = "bn"


class ProgressStatus(StrEnum):
    not_started = "not_started"
    in_progress = "in_progress"
    completed = "completed"


class ChatRole(StrEnum):
    user = "user"
    assistant = "assistant"


class ProjectStatus(StrEnum):
    draft = "draft"
    submitted = "submitted"
    reviewed = "reviewed"


class OpportunityCategory(StrEnum):
    gov_scholarship = "gov_scholarship"
    private_scholarship = "private_scholarship"
    merit_scholarship = "merit_scholarship"
    financial_assistance = "financial_assistance"
    stipend = "stipend"
    national_competition = "national_competition"
    international_competition = "international_competition"
    hackathon = "hackathon"
    ai_olympiad = "ai_olympiad"
    cultural = "cultural"
    sports = "sports"
    research = "research"
    internship = "internship"
    study_abroad = "study_abroad"


class VerificationStatus(StrEnum):
    unverified = "unverified"
    verified = "verified"
    rejected = "rejected"


class ApplicationStatus(StrEnum):
    planned = "planned"
    applied = "applied"
    accepted = "accepted"
    rejected = "rejected"


class SkillKind(StrEnum):
    course = "course"
    skill = "skill"
    certificate = "certificate"
    project = "project"
    award = "award"
    scholarship = "scholarship"
    competition = "competition"
    sport = "sport"
    cultural = "cultural"
    leadership = "leadership"
    volunteering = "volunteering"


class SessionStatus(StrEnum):
    requested = "requested"
    scheduled = "scheduled"
    completed = "completed"
    cancelled = "cancelled"


class TaskStatus(StrEnum):
    todo = "todo"
    done = "done"


class SupportResourceKind(StrEnum):
    helpline = "helpline"
    counsellor = "counsellor"
    organisation = "organisation"


class SupportTopic(StrEnum):
    stress = "stress"
    study_pressure = "study_pressure"
    relationships = "relationships"
    feeling_low = "feeling_low"
    other = "other"


class SupportRequestStatus(StrEnum):
    open = "open"
    in_progress = "in_progress"
    closed = "closed"


# ---------- Billing (Business & Revenue module, phase 1) ----------


class BillingCycle(StrEnum):
    monthly = "monthly"
    yearly = "yearly"


class SubscriptionStatus(StrEnum):
    active = "active"
    canceled = "canceled"  # ended early: replaced by another plan, or ended by an admin
    expired = "expired"  # the paid period ran out


class PaymentStatus(StrEnum):
    initiated = "initiated"
    paid = "paid"
    failed = "failed"
    canceled = "canceled"
    refunded = "refunded"


class PaymentProvider(StrEnum):
    test = "test"  # built-in test gateway: no money moves
    aamarpay = "aamarpay"  # planned: settings only, no integration yet


class CouponKind(StrEnum):
    percent = "percent"
    fixed = "fixed"  # BDT off


class ExpenseCategory(StrEnum):
    ai_api = "ai_api"
    hosting = "hosting"
    operations = "operations"
    marketing = "marketing"
    salaries = "salaries"
    other = "other"


class InstitutionKind(StrEnum):
    school = "school"
    college = "college"
    university = "university"
    madrasa = "madrasa"
    coaching = "coaching"
    other = "other"


class TeacherApplicationStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"  # sent back with a reason; the person can apply again
    withdrawn = "withdrawn"


class InstitutionStatus(StrEnum):
    pending = "pending"  # registered, not yet checked by an IccheGhuri admin
    verified = "verified"
    suspended = "suspended"


class MemberRole(StrEnum):
    student = "student"  # takes a licence seat
    teacher = "teacher"
    admin = "admin"  # institution admin: invites members, sees licences and invoices


class InviteStatus(StrEnum):
    pending = "pending"
    accepted = "accepted"
    declined = "declined"
    revoked = "revoked"


class PartnerKind(StrEnum):
    corporate = "corporate"
    ngo = "ngo"
    institution = "institution"
    government = "government"
    other = "other"


class PartnerStatus(StrEnum):
    prospect = "prospect"
    active = "active"
    inactive = "inactive"


class CompetencyLevel(StrEnum):
    """UNESCO AI Competency Framework for Students: the three progression levels."""

    understand = "understand"
    apply = "apply"
    create = "create"


class ProductKind(StrEnum):
    academy = "academy"  # unlocks one learning academy (exam, capstone, academy certificate)
    verified_certificate = "verified_certificate"  # per course: final exam -> Verified badge
    project_evaluation = "project_evaluation"  # per project: a teacher scores it against the rubric


class AssessmentKind(StrEnum):
    practice = "practice"  # placement and topic tests, listed on /assessment
    final_exam = "final_exam"  # academy exam or verified-certificate exam: limited attempts, no answer review


class AssessmentTier(StrEnum):
    basic = "basic"
    advanced = "advanced"  # Student Plus and up


class CertificateKind(StrEnum):
    completion = "completion"  # every lesson of a course done (free)
    academy = "academy"  # every available course of an academy, its exam and its capstone


def str_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )
