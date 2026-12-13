"""Business & Revenue module, phase 1: subscription plans, subscriptions, payments and invoices.

Amounts are whole Bangladeshi taka (integers): every plan price is a whole number, and SSLCommerz takes BDT.
Financial tables never hold academic data, and payments never store card numbers.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin
from app.models.enums import BillingCycle, CouponKind, ExpenseCategory, PaymentProvider, PaymentStatus, SubscriptionStatus, str_enum


class SubscriptionPlan(IdMixin, TimestampMixin, Base):
    __tablename__ = "subscription_plans"

    slug: Mapped[str] = mapped_column(String(40), unique=True)  # free, plus, pro, institution
    name: Mapped[str] = mapped_column(String(80))
    tagline: Mapped[str] = mapped_column(String(200), default="")
    price_monthly: Mapped[int] = mapped_column(Integer, default=0)  # BDT
    price_yearly: Mapped[int] = mapped_column(Integer, default=0)  # BDT
    currency: Mapped[str] = mapped_column(String(3), default="BDT")
    # [{"label": "AI Tutor: 100 messages a day", "soon": false}]. "soon" marks a feature that has not shipped yet:
    # it is shown, never sold as available.
    features: Mapped[list[dict]] = mapped_column(JSON, default=list)
    # Enforced limits, e.g. {"ai_messages_per_day": 30}. Missing keys fall back to the global settings.
    limits: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # inactive plans can't be bought
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)  # listed on the pricing page
    contact_sales: Mapped[bool] = mapped_column(Boolean, default=False)  # custom pricing (institutions)
    highlight: Mapped[bool] = mapped_column(Boolean, default=False)  # "Most popular"
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class Subscription(IdMixin, TimestampMixin, Base):
    """A paid period on a plan. A student has at most one `active` row; the free plan needs none."""

    __tablename__ = "subscriptions"
    __table_args__ = (Index("ix_subscriptions_user_status", "user_id", "status"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subscription_plans.id", ondelete="RESTRICT"), index=True)
    billing_cycle: Mapped[BillingCycle] = mapped_column(str_enum(BillingCycle, "subscription_cycle"))
    status: Mapped[SubscriptionStatus] = mapped_column(str_enum(SubscriptionStatus, "subscription_status"),
                                                       default=SubscriptionStatus.active)
    current_period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    # Payments are one-off (no card on file), so nothing renews by itself. Cancelling only stops reminders and
    # marks that the student will move to Free when the paid period ends.
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, default=False)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Granted through a scholarship (ScholarshipGrant): no payment, so it adds nothing to MRR.
    sponsored: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())

    plan: Mapped[SubscriptionPlan] = relationship(lazy="joined")


class Payment(IdMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (Index("ix_payments_status_created", "status", "created_at"),
                      CheckConstraint("(plan_id IS NULL) <> (product_id IS NULL)", name="plan_xor_product"))

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Exactly one of plan_id (a plan period) or product_id (a one-off product, phase 5).
    plan_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("subscription_plans.id", ondelete="RESTRICT"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    target: Mapped[str] = mapped_column(String(36), default="", server_default="")  # see Entitlement.target
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("subscriptions.id", ondelete="SET NULL"))
    billing_cycle: Mapped[BillingCycle | None] = mapped_column(str_enum(BillingCycle, "payment_cycle"))  # None for products
    amount: Mapped[int] = mapped_column(Integer)  # BDT actually charged (after any coupon)
    list_amount: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # plan price before the coupon
    discount_amount: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    coupon_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("coupons.id", ondelete="SET NULL"))
    currency: Mapped[str] = mapped_column(String(3), default="BDT")
    provider: Mapped[PaymentProvider] = mapped_column(str_enum(PaymentProvider, "payment_provider"))
    status: Mapped[PaymentStatus] = mapped_column(str_enum(PaymentStatus, "payment_status"), default=PaymentStatus.initiated)
    tran_id: Mapped[str] = mapped_column(String(30), unique=True)  # our id, sent to the gateway
    provider_ref: Mapped[str | None] = mapped_column(String(100))  # SSLCommerz val_id
    bank_tran_id: Mapped[str | None] = mapped_column(String(100))
    method: Mapped[str | None] = mapped_column(String(60))  # e.g. "BKASH-BKash", "VISA-Dutch Bangla"
    failure_reason: Mapped[str | None] = mapped_column(String(300))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refund_reason: Mapped[str | None] = mapped_column(String(300))
    refunded_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    # Gateway status fields kept for support (session key, risk level). Never card numbers.
    details: Mapped[dict] = mapped_column(JSON, default=dict)

    plan: Mapped[SubscriptionPlan | None] = relationship(lazy="joined", foreign_keys=[plan_id])
    product: Mapped["Product | None"] = relationship(lazy="joined", foreign_keys=[product_id])

    @property
    def item_name(self) -> str:
        return self.plan.name if self.plan else self.product.name if self.product else "Item"
    coupon: Mapped["Coupon | None"] = relationship(lazy="joined", foreign_keys=[coupon_id])


class Invoice(IdMixin, TimestampMixin, Base):
    """Issued once per paid payment. Plan, price and buyer are copied so later edits never change an old invoice."""

    __tablename__ = "invoices"

    number: Mapped[str] = mapped_column(String(40), unique=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payments.id", ondelete="CASCADE"), unique=True)
    plan_name: Mapped[str] = mapped_column(String(80))
    billing_cycle: Mapped[BillingCycle | None] = mapped_column(str_enum(BillingCycle, "invoice_cycle"))  # None for products
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="BDT")
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    billed_name: Mapped[str] = mapped_column(String(120))
    billed_email: Mapped[str] = mapped_column(String(320))
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)


# ---------- phase 2: coupons, scholarships, expenses ----------


class Coupon(IdMixin, TimestampMixin, Base):
    """A discount code for a campaign. Codes are stored upper-case and matched case-insensitively."""

    __tablename__ = "coupons"

    code: Mapped[str] = mapped_column(String(40), unique=True)
    description: Mapped[str] = mapped_column(String(200), default="")
    kind: Mapped[CouponKind] = mapped_column(str_enum(CouponKind, "coupon_kind"))
    value: Mapped[int] = mapped_column(Integer)  # percent (1-90) or BDT off
    # Paid plan slugs it works on, and billing cycles. Empty = every paid plan / both cycles.
    plan_slugs: Mapped[list[str]] = mapped_column(JSON, default=list)
    cycles: Mapped[list[str]] = mapped_column(JSON, default=list)
    max_redemptions: Mapped[int | None] = mapped_column(Integer)  # across everyone; None = unlimited
    per_user_limit: Mapped[int] = mapped_column(Integer, default=1)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class CouponRedemption(IdMixin, TimestampMixin, Base):
    """Written when a discounted payment is paid, so failed or abandoned checkouts never use up a coupon."""

    __tablename__ = "coupon_redemptions"

    coupon_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("coupons.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payments.id", ondelete="CASCADE"), unique=True)
    discount_amount: Mapped[int] = mapped_column(Integer)


class ScholarshipGrant(IdMixin, TimestampMixin, Base):
    """Sponsored access: an admin gives a student a plan for some months at no cost, optionally naming the sponsor."""

    __tablename__ = "scholarship_grants"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subscription_plans.id", ondelete="RESTRICT"))
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("subscriptions.id", ondelete="SET NULL"))
    months: Mapped[int] = mapped_column(Integer)
    sponsor: Mapped[str | None] = mapped_column(String(120))  # e.g. an NGO or company
    partner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("partners.id", ondelete="SET NULL"), index=True)
    note: Mapped[str | None] = mapped_column(String(300))
    granted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    plan: Mapped[SubscriptionPlan] = relationship(lazy="joined")


class Expense(IdMixin, TimestampMixin, Base):
    __tablename__ = "expenses"
    __table_args__ = (Index("ix_expenses_incurred_on", "incurred_on"),)

    category: Mapped[ExpenseCategory] = mapped_column(str_enum(ExpenseCategory, "expense_category"))
    description: Mapped[str] = mapped_column(String(200))
    vendor: Mapped[str | None] = mapped_column(String(120))
    amount: Mapped[int] = mapped_column(Integer)  # BDT
    incurred_on: Mapped[date] = mapped_column(Date)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class BusinessInsight(IdMixin, TimestampMixin, Base):
    """An AI-written business summary (phase 4), kept so admins can reread it without another model call.

    Written only from the aggregate `snapshot` stored alongside it: no names, emails or learning records.
    """

    __tablename__ = "business_insights"

    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    provider: Mapped[str] = mapped_column(String(60), default="")
    headline: Mapped[str] = mapped_column(String(300))
    content: Mapped[dict] = mapped_column(JSON, default=dict)  # {"insights": [...], "actions": [...]}
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict)  # the numbers the model was given
