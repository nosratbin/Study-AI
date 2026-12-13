"""Schemas for the Business & Revenue module (phase 1)."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.models.enums import BillingCycle, CouponKind, ExpenseCategory, PaymentProvider, PaymentStatus, SubscriptionStatus

Slug = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[a-z0-9][a-z0-9-]{1,39}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Tagline = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
FeatureLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Price = Annotated[int, Field(ge=0, le=500_000)]  # SSLCommerz takes up to 500,000 BDT


class PlanFeature(BaseModel):
    label: FeatureLabel
    soon: bool = False


class PlanLimits(BaseModel):
    ai_messages_per_day: Annotated[int, Field(ge=1, le=10_000)] | None = None
    advanced_assessments: bool | None = None  # phase 5: the advanced assessment tier
    learning_analytics: bool | None = None  # the student analytics page
    priority_reviews: bool | None = None  # Project Lab reviews before free students' projects
    ai_coach: bool | None = None  # Student Pro: weekly AI coach plan
    mock_interviews: bool | None = None  # Student Pro: AI mock interviews
    detailed_feedback: bool | None = None  # Student Pro: detailed AI project feedback


class PlanOut(BaseModel):
    id: str
    slug: str
    name: str
    tagline: str
    price_monthly: int
    price_yearly: int
    currency: str
    features: list[PlanFeature]
    limits: PlanLimits
    contact_sales: bool
    highlight: bool


class PlanAdminOut(PlanOut):
    is_active: bool
    is_public: bool
    order_index: int
    active_subscribers: int


class PlanIn(BaseModel):
    slug: Slug
    name: Name
    tagline: Tagline = ""
    price_monthly: Price = 0
    price_yearly: Price = 0
    features: list[PlanFeature] = Field(default_factory=list, max_length=20)
    limits: PlanLimits = Field(default_factory=PlanLimits)
    is_active: bool = True
    is_public: bool = True
    contact_sales: bool = False
    highlight: bool = False
    order_index: Annotated[int, Field(ge=0, le=1000)] = 0


class PlanUpdate(BaseModel):
    """Slug is fixed once created (links and the Free plan depend on it)."""

    name: Name | None = None
    tagline: Tagline | None = None
    price_monthly: Price | None = None
    price_yearly: Price | None = None
    features: list[PlanFeature] | None = Field(default=None, max_length=20)
    limits: PlanLimits | None = None
    is_active: bool | None = None
    is_public: bool | None = None
    contact_sales: bool | None = None
    highlight: bool | None = None
    order_index: Annotated[int, Field(ge=0, le=1000)] | None = None


CouponCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{2,39}$")]


class CheckoutIn(BaseModel):
    plan_slug: Slug
    billing_cycle: BillingCycle = BillingCycle.monthly
    coupon_code: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] | None = None


class QuoteIn(CheckoutIn):
    pass


class QuoteOut(BaseModel):
    plan_slug: str
    billing_cycle: BillingCycle
    list_amount: int
    discount_amount: int
    amount: int
    coupon_code: str | None
    coupon_description: str | None


class CheckoutOut(BaseModel):
    tran_id: str
    checkout_url: str
    provider: PaymentProvider


class SubscriptionOut(BaseModel):
    id: str
    plan: PlanOut
    billing_cycle: BillingCycle
    status: SubscriptionStatus
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    sponsored: bool = False
    sponsor: str | None = None


class PaymentOut(BaseModel):
    product_slug: str | None = None  # set for one-off products (phase 5)
    id: str
    tran_id: str
    plan_name: str
    billing_cycle: BillingCycle | None  # None for one-off products
    amount: int
    list_amount: int
    discount_amount: int
    coupon_code: str | None
    currency: str
    provider: PaymentProvider
    status: PaymentStatus
    method: str | None
    failure_reason: str | None
    created_at: datetime
    paid_at: datetime | None
    refunded_at: datetime | None
    refund_reason: str | None
    invoice_id: str | None


class InvoiceOut(BaseModel):
    id: str
    number: str
    plan_name: str
    billing_cycle: BillingCycle | None  # None for one-off products
    amount: int
    currency: str
    period_start: datetime
    period_end: datetime
    billed_name: str
    billed_email: str
    issued_at: datetime
    note: str | None
    tran_id: str
    provider: PaymentProvider
    method: str | None
    list_amount: int
    discount_amount: int
    coupon_code: str | None
    status: PaymentStatus
    refunded_at: datetime | None


class InstitutionCover(BaseModel):
    institution_name: str
    plan_name: str
    ends_on: date


class BillingMeOut(BaseModel):
    plan: PlanOut | None  # None until plans are seeded
    institution: InstitutionCover | None = None  # a licence that gives this student a plan
    subscription: SubscriptionOut | None
    ai_daily_limit: int
    payments: list[PaymentOut]
    test_mode: bool
    payments_enabled: bool


class TestCompleteIn(BaseModel):
    outcome: Literal["paid", "failed", "canceled"]


class AdminPaymentOut(PaymentOut):
    user_name: str
    user_email: str


class PlanBreakdown(BaseModel):
    slug: str
    name: str
    active_subscribers: int
    mrr: int


class RevenueOverviewOut(BaseModel):
    """Definitions are in app/services/revenue.py."""

    currency: str
    test_mode: bool
    provider: str
    total_revenue: int  # payments still paid (refunds excluded), all time
    revenue_30d: int
    mrr: int  # from what active subscribers actually paid
    arr: int
    active_subscribers: int  # paying + sponsored
    paying_subscribers: int
    sponsored_subscribers: int
    paid_transactions: int
    failed_transactions_30d: int
    arpu: int  # MRR per paying subscriber
    conversion_rate: float | None  # % of students who ever paid
    churn_rate_30d: float
    new_paying_30d: int
    cac_30d: int | None
    ltv: int | None
    refunds_30d: int
    one_off_revenue_30d: int = 0
    discounts_30d: int
    expenses_30d: int
    gross_profit_30d: int
    ai_cost_per_student_30d: float | None
    students: int
    student_mrr: int
    institution_mrr: int  # running, paid licences: amount / term in months
    institutions_active: int
    licensed_seats: int
    seats_used: int
    licenses_unpaid: int
    licenses_expiring_30d: int
    institution_revenue_30d: int
    partners_active: int
    plans: list[PlanBreakdown]
    daily_revenue: list[dict]  # [{"date": "2026-12-01", "amount": 398}] for the last 30 days (Bangladesh days)


class RefundIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class RefundOut(BaseModel):
    payment: "AdminPaymentOut"
    manual_refund_required: bool  # SSLCommerz: return the money in the merchant panel


# ---------- coupons ----------


class CouponIn(BaseModel):
    code: CouponCode
    description: Tagline = ""
    kind: CouponKind
    value: Annotated[int, Field(ge=1, le=100_000)]
    plan_slugs: list[Slug] = Field(default_factory=list, max_length=10)
    cycles: list[BillingCycle] = Field(default_factory=list, max_length=2)
    max_redemptions: Annotated[int, Field(ge=1, le=1_000_000)] | None = None
    per_user_limit: Annotated[int, Field(ge=1, le=100)] = 1
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def _check(self):
        if self.kind == CouponKind.percent and self.value > 90:
            raise ValueError("A percentage coupon can be at most 90%. Use a scholarship for free access.")
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("The end date must be after the start date.")
        return self


class CouponUpdate(BaseModel):
    """Code, kind and value are fixed once created, so past redemptions stay explainable."""

    description: Tagline | None = None
    plan_slugs: list[Slug] | None = Field(default=None, max_length=10)
    cycles: list[BillingCycle] | None = Field(default=None, max_length=2)
    max_redemptions: Annotated[int, Field(ge=1, le=1_000_000)] | None = None
    per_user_limit: Annotated[int, Field(ge=1, le=100)] | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None


class CouponOut(BaseModel):
    id: str
    code: str
    description: str
    kind: CouponKind
    value: int
    plan_slugs: list[str]
    cycles: list[str]
    max_redemptions: int | None
    per_user_limit: int
    starts_at: datetime | None
    ends_at: datetime | None
    is_active: bool
    redemptions: int
    discount_total: int
    created_at: datetime


# ---------- scholarships ----------


class ScholarshipIn(BaseModel):
    # A lookup of an existing account, so no deliverability rules (demo accounts use a reserved domain).
    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")]
    plan_slug: Slug
    months: Annotated[int, Field(ge=1, le=24)]
    sponsor: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None
    partner_id: str | None = None  # a partner sponsors it; its name becomes the sponsor
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None


class ScholarshipOut(BaseModel):
    id: str
    student_name: str
    student_email: str
    plan_name: str
    months: int
    sponsor: str | None
    partner_id: str | None = None
    note: str | None
    starts_at: datetime | None
    ends_at: datetime | None
    status: Literal["active", "ended", "revoked"]
    created_at: datetime


# ---------- expenses ----------

Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]


class ExpenseIn(BaseModel):
    category: ExpenseCategory
    description: Description
    vendor: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None
    amount: Annotated[int, Field(ge=1, le=100_000_000)]
    incurred_on: date


class ExpenseUpdate(BaseModel):
    category: ExpenseCategory | None = None
    description: Description | None = None
    vendor: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None
    amount: Annotated[int, Field(ge=1, le=100_000_000)] | None = None
    incurred_on: date | None = None


class ExpenseOut(BaseModel):
    id: str
    category: ExpenseCategory
    description: str
    vendor: str | None
    amount: int
    incurred_on: date
    created_at: datetime


class ReportOut(BaseModel):
    period: Literal["monthly", "quarterly", "annual"]
    year: int
    currency: str
    rows: list[dict]
    totals: dict
