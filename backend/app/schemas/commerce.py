from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

from app.models.enums import PaymentProvider, ProductKind
from app.schemas.student import CourseCard


class ProductOut(BaseModel):
    id: str
    slug: str
    kind: ProductKind
    name: str
    description: str
    price: int
    currency: str
    included_in_plans: list[str]
    is_active: bool


class Access(BaseModel):
    """What the student has for one product."""

    product: ProductOut | None  # None when it isn't sold (yet)
    owned: bool  # bought it
    via_plan: bool  # their plan includes it
    has_access: bool


class ExamInfo(BaseModel):
    id: str
    title: str
    question_count: int
    time_limit_min: int | None
    pass_percent: int | None
    max_attempts: int | None
    attempts_used: int
    passed: bool
    best_percent: int | None
    can_start: bool
    blocked_reason: str | None  # why can_start is false, in plain words


class CapstoneInfo(BaseModel):
    challenge_id: str
    slug: str
    title: str
    summary: str
    project_id: str | None
    project_status: str | None
    score: int | None
    pass_score: int
    passed: bool


class AcademyCard(BaseModel):
    slug: str
    name: str
    summary: str
    competencies: list[str]  # UNESCO levels the courses cover, in order
    course_count: int
    available_count: int
    coming_soon: bool
    percent: int  # share of available courses completed
    access: Access
    certificate_code: str | None


class AcademyDetail(AcademyCard):
    description: str
    courses: list[CourseCard]
    exam: ExamInfo | None  # None until an exam is reviewed and published
    capstone: CapstoneInfo | None
    courses_done: bool


class PurchaseIn(BaseModel):
    product_slug: str = Field(min_length=1, max_length=80)
    target: str | None = Field(default=None, max_length=36)  # course id or project id for per-item products
    coupon_code: str | None = Field(default=None, max_length=40)


class PurchaseQuoteOut(BaseModel):
    product_slug: str
    list_amount: int
    discount_amount: int
    amount: int
    coupon_code: str | None
    coupon_description: str | None


class PurchaseOut(BaseModel):
    tran_id: str
    checkout_url: str
    provider: PaymentProvider


class EntitlementOut(BaseModel):
    id: str
    product: ProductOut
    target: str
    target_title: str | None
    granted_at: datetime
    used_at: datetime | None


class VerificationOut(BaseModel):
    course_id: str
    available: bool  # the course has a published verification exam
    access: Access
    course_completed: bool
    verified: bool
    certificate_code: str | None
    score_percent: int | None
    exam: ExamInfo | None


# ---------- admin ----------


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=300)
    price: Annotated[int, Field(ge=10, le=1_000_000)] | None = None  # the gateway's minimum is 10 BDT
    included_in_plans: list[Annotated[str, Field(max_length=40)]] | None = None
    is_active: bool | None = None


class AdminQuestion(BaseModel):
    id: str
    prompt: str
    options: list[str]
    correct_option: int  # admin only: never in a student response
    explanation: str | None
    topic_tag: str


class AdminExam(BaseModel):
    id: str
    title: str
    topic: str
    kind: str
    tier: str
    academy_name: str | None
    course_title: str | None
    is_published: bool
    time_limit_min: int | None
    pass_percent: int | None
    max_attempts: int | None
    questions: list[AdminQuestion]


class ExamUpdate(BaseModel):
    is_published: bool | None = None
    time_limit_min: Annotated[int, Field(ge=5, le=180)] | None = None
    pass_percent: Annotated[int, Field(ge=40, le=100)] | None = None
    max_attempts: Annotated[int, Field(ge=1, le=10)] | None = None


class QuestionUpdate(BaseModel):
    prompt: str | None = Field(default=None, min_length=5, max_length=2000)
    options: list[Annotated[str, Field(min_length=1, max_length=300)]] | None = None
    correct_option: Annotated[int, Field(ge=0, le=5)] | None = None
    explanation: str | None = Field(default=None, max_length=2000)

    @field_validator("options")
    @classmethod
    def _options(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and (len(v) < 2 or len(v) > 6 or len({o.strip() for o in v}) != len(v)):
            raise ValueError("Give 2 to 6 different options.")
        return v
