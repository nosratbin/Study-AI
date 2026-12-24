"""Teacher applications: what the applicant sends, what they see back, and what an admin sees and decides."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints, field_validator, model_validator

from app.models.enums import TeacherApplicationStatus
from app.schemas.auth import reject_alias
from app.schemas.growth import HttpsUrl, text

# Anyone can open one of these, so they say nothing about where a person works. Mirrored in web/src/lib/validation.ts.
PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "ymail.com", "rocketmail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "icloud.com",
    "me.com", "proton.me", "protonmail.com", "aol.com", "mail.com", "gmx.com", "zoho.com", "yandex.com",
}


def _work_email(v: str) -> str:
    v = reject_alias(v).lower()
    domain = v.rpartition("@")[2]
    if domain in PERSONAL_DOMAINS or domain.startswith("yahoo."):
        raise ValueError("Use the address your institution gave you, or leave this empty")
    return v


def _subjects(v: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for s in v:
        seen.setdefault(s.casefold(), s)
    return list(seen.values())


def _blank_to_none(v):
    return None if isinstance(v, str) and not v.strip() else v


class TeacherApplicationIn(BaseModel):
    institution: text(2, 200)
    position: text(2, 120)
    subjects: Annotated[list[text(2, 60)], AfterValidator(_subjects)] = Field(min_length=1, max_length=8)
    work_email: Annotated[EmailStr, AfterValidator(_work_email)] | None = Field(default=None, max_length=320)
    proof_url: HttpsUrl = None
    eiin: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")] | None = None
    note: text(0, 1000) = ""
    is_adult: Literal[True]

    _blank = field_validator("work_email", "eiin", mode="before")(_blank_to_none)

    @model_validator(mode="after")
    def _something_to_check(self):
        if not (self.work_email or self.proof_url or self.eiin):
            raise ValueError("Give us at least one thing to check: a work email, a staff page or your institution's EIIN")
        return self


class WorkEmailCodeIn(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]


class TeacherApplicationOut(BaseModel):
    id: str
    status: TeacherApplicationStatus
    institution: str
    position: str
    subjects: list[str]
    work_email: str | None
    work_email_verified: bool
    resend_after: int  # seconds until another code may be sent
    proof_url: str | None
    eiin: str | None
    note: str
    created_at: datetime
    decided_at: datetime | None
    reason: str | None  # why it was sent back; an approval's note is for admins only


class TeacherApplicationState(BaseModel):
    verified: bool
    blocked: str | None  # why this account can't apply, in words for the person
    application: TeacherApplicationOut | None  # the newest one


Check = Literal["staff_page", "phone_call", "vouched"]


class ApproveIn(BaseModel):
    checks: list[Check] = Field(min_length=1, max_length=3)
    note: text(5, 1000)


class RejectIn(BaseModel):
    reason: text(5, 1000)


class TeacherApplicationAdminOut(BaseModel):
    id: str
    status: TeacherApplicationStatus
    full_name: str
    email: str
    account_created_at: datetime
    institution: str
    position: str
    subjects: list[str]
    work_email: str | None
    work_email_verified: bool
    work_email_taken: bool  # another account uses it: as its sign-in, or on its own approved application
    proof_url: str | None
    eiin: str | None
    note: str
    vouched_by: str | None  # a verified institution that has this person as staff, or has invited them as staff
    earlier: int  # applications this person sent before this one
    created_at: datetime
    checks: list[str]
    decided_by_name: str | None
    decided_at: datetime | None
    decision_note: str | None


class TeacherApplicationPage(BaseModel):
    items: list[TeacherApplicationAdminOut]
    total: int
