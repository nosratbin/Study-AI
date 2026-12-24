"""Business & Revenue module, phase 1: plans, entitlements, checkout, payment gateways and activation.

Payments are one-off: the student pays for a month or a year and nothing is charged again by itself (no card on file),
so renewing is paying again. Paying for the plan you already have extends it; paying for another plan replaces the
current one from today (no proration in phase 1).

Gateways
- test: the built-in test gateway. The web app shows a checkout page where the student picks pay, fail or cancel.
  No money moves. Default, so the whole flow works offline and in tests.
- aamarpay: planned, not built. The name and settings exist so the credentials can be filled in; choosing it turns
  checkout off (payments_enabled is False) until the integration is written. See docs/REVENUE-REMAINING.md, "Payments".
"""

import calendar
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.models import Coupon, CouponRedemption, Invoice, Payment, ScholarshipGrant, Subscription, SubscriptionPlan, User
from app.models.enums import BillingCycle, CouponKind, PaymentProvider, PaymentStatus, Role, SubscriptionStatus
from app.services.notify import notify

FREE_SLUG = "free"
MIN_AMOUNT = 10  # BDT, the lowest price a checkout takes


def aware(dt: datetime | None) -> datetime | None:
    """SQLite drops tzinfo; everything stored is UTC."""
    return dt.replace(tzinfo=UTC) if dt and dt.tzinfo is None else dt


def add_months(dt: datetime, months: int) -> datetime:
    """Calendar months, clamping the day (31 Jan + 1 month = 28/29 Feb)."""
    m = dt.month - 1 + months
    year, month = dt.year + m // 12, m % 12 + 1
    return dt.replace(year=year, month=month, day=min(dt.day, calendar.monthrange(year, month)[1]))


def period_end(start: datetime, cycle: BillingCycle) -> datetime:
    return add_months(start, 12 if cycle == BillingCycle.yearly else 1)


def price(plan: SubscriptionPlan, cycle: BillingCycle) -> int:
    return plan.price_yearly if cycle == BillingCycle.yearly else plan.price_monthly


# ---------- plans and entitlements ----------


def plan_by_slug(db: Session, slug: str) -> SubscriptionPlan | None:
    return db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == slug))


def current_subscription(db: Session, user_id: uuid.UUID) -> Subscription | None:
    """The user's active subscription, expiring it first if its paid period is over (no scheduler needed)."""
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id, Subscription.status == SubscriptionStatus.active)
                    .order_by(Subscription.current_period_end.desc()))
    if sub and aware(sub.current_period_end) <= datetime.now(UTC):
        sub.status = SubscriptionStatus.expired
        sub.ended_at = aware(sub.current_period_end)
        db.commit()
        return None
    return sub


def plan_rank(plan: SubscriptionPlan) -> tuple[int, int]:
    """Higher is better: the AI allowance first (no limit = the global cap, the most), then the monthly price."""
    limit = (plan.limits or {}).get("ai_messages_per_day")
    return (limit if isinstance(limit, int) and limit > 0 else 10**9, plan.price_monthly)


def institution_plan(db: Session, user: User) -> SubscriptionPlan | None:
    from app.services.institutions import covering_license  # institutions imports this module

    lic = covering_license(db, user)
    return lic.plan if lic else None


def effective_plan(db: Session, user: User) -> SubscriptionPlan | None:
    """The plan whose limits apply: the better of the student's own plan and their institution's licence plan,
    else Free. None when plans have not been seeded."""
    if user.role == Role.student:
        sub = current_subscription(db, user.id)
        plans = [p for p in (sub.plan if sub else None, institution_plan(db, user)) if p]
        if plans:
            return max(plans, key=plan_rank)
    return plan_by_slug(db, FREE_SLUG)


def effective_plans(db: Session, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, SubscriptionPlan | None]:
    """`effective_plan` for many students in three queries, for reports. Same rules; it never writes expiries."""
    from app.services.institutions import covering_licenses  # institutions imports this module

    # Later rows win, so the longest-running subscription is kept, as in current_subscription.
    own = {s.user_id: s.plan for s in db.scalars(
        select(Subscription).where(Subscription.user_id.in_(user_ids), Subscription.status == SubscriptionStatus.active,
                                   Subscription.current_period_end > datetime.now(UTC)).order_by(Subscription.current_period_end))}
    licensed = {uid: lic.plan for uid, lic in covering_licenses(db, user_ids).items()}
    free = plan_by_slug(db, FREE_SLUG)
    return {uid: max((p for p in (own.get(uid), licensed.get(uid)) if p), key=plan_rank, default=free) for uid in user_ids}


def plan_allows(db: Session, user: User, flag: str) -> bool:
    """A yes/no plan feature kept in `limits` (advanced_assessments, learning_analytics, priority_reviews)."""
    plan = effective_plan(db, user)
    return bool(plan and (plan.limits or {}).get(flag))


def ai_daily_limit(db: Session, user: User) -> int:
    """AI Tutor messages a day: the plan's limit, never above the global AI_MESSAGES_PER_DAY cap. Staff use the cap."""
    s = get_settings()
    if user.is_guest:
        return min(s.ai_messages_per_day, s.guest_ai_messages_per_day)
    if user.role != Role.student:
        return s.ai_messages_per_day
    return plan_daily_limit(effective_plan(db, user))


def plan_daily_limit(plan: SubscriptionPlan | None) -> int:
    cap = get_settings().ai_messages_per_day
    limit = (plan.limits or {}).get("ai_messages_per_day") if plan else None
    return min(cap, int(limit)) if isinstance(limit, int) and limit > 0 else cap


# ---------- checkout ----------


def new_tran_id() -> str:
    return "IG" + secrets.token_hex(8).upper()


def check_can_buy(user: User) -> None:
    if user.is_guest:
        raise ApiError(403, "guest_cannot_pay", "Guest accounts can't buy a plan. Create a free account first.")
    profile = user.student_profile
    if profile and profile.is_minor and not profile.guardian_consent_at:
        raise ApiError(403, "guardian_consent_required", "A parent or guardian needs to agree before you buy a plan.")


def check_purchasable(plan: SubscriptionPlan, cycle: BillingCycle) -> int:
    if not plan.is_active or plan.contact_sales or plan.slug == FREE_SLUG:
        raise ApiError(400, "plan_not_purchasable", "This plan can't be bought online.")
    amount = price(plan, cycle)
    if amount < MIN_AMOUNT:
        raise ApiError(400, "plan_not_purchasable", "This plan has no price for that billing period.")
    return amount


@dataclass
class Quote:
    list_amount: int
    discount: int
    amount: int
    coupon: Coupon | None


OPEN_CHECKOUT_WINDOW = timedelta(minutes=30)  # how long an unpaid checkout holds its item or coupon


def normalise_code(code: str) -> str:
    return code.strip().upper()


def _coupon_error(message: str) -> ApiError:
    return ApiError(400, "coupon_invalid", message, details=[{"field": "coupon_code", "message": message}])


def quote(db: Session, user: User, plan: SubscriptionPlan, cycle: BillingCycle, code: str | None) -> Quote:
    """The price this student pays for `plan`/`cycle`, after an optional coupon. Raises coupon_invalid with the reason."""
    return apply_coupon(db, user, check_purchasable(plan, cycle), plan.slug, plan.name, cycle, code)


def apply_coupon(db: Session, user: User, list_amount: int, item_slug: str, item_name: str, cycle: BillingCycle | None,
                 code: str | None) -> Quote:
    """A coupon's `plan_slugs` may also name products (phase 5). A coupon limited to billing cycles never fits a product."""
    if not code or not code.strip():
        return Quote(list_amount, 0, list_amount, None)
    c = db.scalar(select(Coupon).where(Coupon.code == normalise_code(code)))
    now = datetime.now(UTC)
    if not c or not c.is_active:
        raise _coupon_error("That coupon code isn't valid.")
    if c.starts_at and aware(c.starts_at) > now:
        raise _coupon_error("That coupon isn't active yet.")
    if c.ends_at and aware(c.ends_at) <= now:
        raise _coupon_error("That coupon has expired.")
    if c.plan_slugs and item_slug not in c.plan_slugs:
        raise _coupon_error(f"That coupon doesn't apply to {item_name}.")
    if c.cycles and (cycle is None or cycle.value not in c.cycles):
        raise _coupon_error(f"That coupon only works on {' or '.join(c.cycles)} billing.")
    # Redemptions are written on payment, so recent unpaid checkouts carrying the coupon hold a place too:
    # otherwise two open checkouts could both be paid past the limit.
    since = now - OPEN_CHECKOUT_WINDOW
    held = [uid for uid, at in db.execute(select(Payment.user_id, Payment.created_at).where(
        Payment.coupon_id == c.id, Payment.status == PaymentStatus.initiated)) if aware(at) > since]
    used = (db.scalar(select(func.count()).select_from(CouponRedemption).where(CouponRedemption.coupon_id == c.id)) or 0) + len(held)
    if c.max_redemptions is not None and used >= c.max_redemptions:
        raise _coupon_error("That coupon has been fully used.")
    mine = (db.scalar(select(func.count()).select_from(CouponRedemption).where(
        CouponRedemption.coupon_id == c.id, CouponRedemption.user_id == user.id)) or 0) + held.count(user.id)
    if mine >= c.per_user_limit:
        raise _coupon_error("You've already used that coupon, or it's on a checkout you haven't finished yet.")
    discount = list_amount * c.value // 100 if c.kind == CouponKind.percent else c.value
    discount = min(discount, list_amount)
    if list_amount - discount < MIN_AMOUNT:
        # A checkout can't go below MIN_AMOUNT. Free access goes through scholarships instead.
        discount = list_amount - MIN_AMOUNT
    return Quote(list_amount, max(0, discount), list_amount - max(0, discount), c)


def start_checkout(db: Session, user: User, plan: SubscriptionPlan, cycle: BillingCycle,
                   coupon_code: str | None = None) -> tuple[Payment, str]:
    """Create the payment and return it with the URL to send the browser to."""
    s = get_settings()
    if not s.payments_enabled:
        raise ApiError(503, "payments_not_configured", "Payments are not set up yet. Please try again later.")
    check_can_buy(user)
    sub = current_subscription(db, user.id)
    if sub and sub.sponsored:
        raise ApiError(409, "scholarship_active", "You have a scholarship plan right now. You can buy a plan once it ends.")
    covered = institution_plan(db, user)
    if covered and plan_rank(plan) <= plan_rank(covered):
        raise ApiError(409, "institution_covered", f"Your institution's licence already gives you {covered.name}.")
    q = quote(db, user, plan, cycle, coupon_code)
    return open_payment(db, user, q, Payment(plan_id=plan.id, billing_cycle=cycle, currency=plan.currency))


def open_payment(db: Session, user: User, q: Quote, payment: Payment) -> tuple[Payment, str]:
    """Fill in the price and gateway for a new plan or product payment, and return its checkout URL."""
    s = get_settings()
    payment.user_id, payment.amount, payment.list_amount, payment.discount_amount = user.id, q.amount, q.list_amount, q.discount
    payment.coupon_id = q.coupon.id if q.coupon else None
    payment.provider, payment.tran_id, payment.details = PaymentProvider(s.payment_provider), new_tran_id(), {}
    db.add(payment)
    db.flush()
    url = f"{s.web_app_url.rstrip('/')}/billing/checkout/{payment.tran_id}"
    db.commit()
    return payment, url


# ---------- activation ----------


def _lock(db: Session, payment: Payment) -> None:
    """One payment change per student at a time: a double click can't pay or refund twice, and two payments can't both
    extend the same period from the same date."""
    db.execute(select(User.id).where(User.id == payment.user_id).with_for_update(key_share=True))
    db.refresh(payment)


def mark_paid(db: Session, payment: Payment, *, provider_ref: str | None = None, bank_tran_id: str | None = None,
              method: str | None = None, details: dict | None = None) -> Payment:
    """Turn a confirmed payment into a subscription period and an invoice. Idempotent: a payment activates once."""
    _lock(db, payment)
    if payment.status == PaymentStatus.paid:
        return payment
    if payment.status not in (PaymentStatus.initiated, PaymentStatus.failed, PaymentStatus.canceled):
        raise ApiError(409, "payment_closed", "This payment can no longer be completed.")
    now = datetime.now(UTC)
    payment.status = PaymentStatus.paid
    payment.paid_at = now
    payment.failure_reason = None
    payment.provider_ref = provider_ref or payment.provider_ref
    payment.bank_tran_id = bank_tran_id or payment.bank_tran_id
    payment.method = (method or payment.method or "")[:60] or None
    payment.details = {**(payment.details or {}), **(details or {})}

    if payment.coupon_id and payment.discount_amount:
        db.add(CouponRedemption(coupon_id=payment.coupon_id, user_id=payment.user_id, payment_id=payment.id,
                                discount_amount=payment.discount_amount))

    user = db.get(User, payment.user_id)
    if payment.product_id:  # one-off product (phase 5): grant it, invoice it, no subscription period
        from app.services.commerce import grant  # commerce imports this module

        grant(db, payment)
        issue_invoice(db, payment, user, now, now, now)
        notify(db, payment.user_id, f"Purchase complete: {payment.product.name}",
               f"Payment of ৳{payment.amount:,} received. Your invoice is ready.", kind="info", link="/billing")
        db.commit()
        return payment

    sub = current_subscription(db, payment.user_id)
    if sub and sub.plan_id == payment.plan_id and not sub.sponsored:
        # Same plan: the new period starts where the current one ends.
        start = aware(sub.current_period_end)
        sub.current_period_end = period_end(start, payment.billing_cycle)
        sub.billing_cycle = payment.billing_cycle
        sub.cancel_at_period_end = False
        sub.canceled_at = None
    else:
        if sub:  # another plan: it ends now and the new one starts today
            sub.status = SubscriptionStatus.canceled
            sub.ended_at = now
            sub.canceled_at = sub.canceled_at or now
        start = now
        sub = Subscription(user_id=payment.user_id, plan_id=payment.plan_id, billing_cycle=payment.billing_cycle,
                           status=SubscriptionStatus.active, current_period_start=now,
                           current_period_end=period_end(now, payment.billing_cycle))
        db.add(sub)
        db.flush()
    payment.subscription_id = sub.id

    plan = payment.plan
    issue_invoice(db, payment, user, now, start, period_end(start, payment.billing_cycle))
    notify(db, payment.user_id, f"You're on {plan.name}",
           f"Payment of ৳{payment.amount:,} received. Your invoice is ready.", kind="info", link="/billing")
    db.commit()
    return payment


def issue_invoice(db: Session, payment: Payment, user: User, now: datetime, start: datetime, end: datetime) -> None:
    db.add(Invoice(
        number=f"INV-{now:%Y%m}-{payment.tran_id[-8:]}", user_id=payment.user_id, payment_id=payment.id,
        plan_name=payment.item_name, billing_cycle=payment.billing_cycle, amount=payment.amount, currency=payment.currency,
        period_start=start, period_end=end, billed_name=user.full_name, billed_email=user.email, issued_at=now,
        note="Test payment: no money was charged." if get_settings().payments_test_mode else None,
    ))


def refund(db: Session, payment: Payment, admin: User, reason: str) -> bool:
    """Refund a paid payment and take back the period it bought. Returns True when the money must be returned by hand
    in the gateway's merchant panel; the test gateway has nothing to return."""
    _lock(db, payment)
    if payment.status != PaymentStatus.paid:
        raise ApiError(409, "not_refundable", "Only paid payments can be refunded.")
    now = datetime.now(UTC)
    payment.status = PaymentStatus.refunded
    payment.refunded_at = now
    payment.refund_reason = reason[:300]
    payment.refunded_by = admin.id
    if payment.product_id:
        from app.services.commerce import revoke

        revoke(db, payment)
    sub = db.get(Subscription, payment.subscription_id) if payment.subscription_id else None
    if sub and sub.status == SubscriptionStatus.active:
        months = 12 if payment.billing_cycle == BillingCycle.yearly else 1
        new_end = add_months(aware(sub.current_period_end), -months)
        if new_end <= now:
            sub.status = SubscriptionStatus.canceled
            sub.ended_at = now
            sub.canceled_at = sub.canceled_at or now
        else:
            sub.current_period_end = new_end
    notify(db, payment.user_id, "Payment refunded",
           f"Your payment of ৳{payment.amount:,} for {payment.item_name} was refunded.", kind="info", link="/billing")
    db.commit()
    return payment.provider != PaymentProvider.test


# ---------- scholarships (sponsored access) ----------


def grant_scholarship(db: Session, admin: User, student: User, plan: SubscriptionPlan, months: int,
                      sponsor: str | None, note: str | None) -> ScholarshipGrant:
    if student.role != Role.student or student.is_guest:
        raise ApiError(400, "not_a_student", "Scholarships can only go to student accounts.")
    if not plan.is_active or plan.contact_sales or plan.slug == FREE_SLUG:
        raise ApiError(400, "plan_not_purchasable", "Pick a paid plan for the scholarship.")
    if current_subscription(db, student.id):
        raise ApiError(409, "already_subscribed", "This student already has an active plan. Let it end or revoke it first.")
    now = datetime.now(UTC)
    sub = Subscription(user_id=student.id, plan_id=plan.id, billing_cycle=BillingCycle.monthly, status=SubscriptionStatus.active,
                       current_period_start=now, current_period_end=add_months(now, months), sponsored=True)
    db.add(sub)
    db.flush()
    grant = ScholarshipGrant(user_id=student.id, plan_id=plan.id, subscription_id=sub.id, months=months,
                             sponsor=(sponsor or "").strip() or None, note=(note or "").strip() or None, granted_by=admin.id)
    db.add(grant)
    by = f" sponsored by {grant.sponsor}" if grant.sponsor else ""
    notify(db, student.id, f"You've received a scholarship: {plan.name}",
           f"{months} month{'s' if months != 1 else ''} of {plan.name}{by}, free of charge.", kind="achievement", link="/billing")
    db.commit()
    return grant


def revoke_scholarship(db: Session, grant: ScholarshipGrant) -> ScholarshipGrant:
    if grant.revoked_at:
        return grant
    now = datetime.now(UTC)
    grant.revoked_at = now
    sub = db.get(Subscription, grant.subscription_id) if grant.subscription_id else None
    if sub and sub.status == SubscriptionStatus.active:
        sub.status = SubscriptionStatus.canceled
        sub.ended_at = now
        sub.canceled_at = now
    db.commit()
    return grant


def mark_unpaid(db: Session, payment: Payment, status: PaymentStatus, reason: str | None = None) -> Payment:
    """Fail or cancel a payment that has not been paid. A paid payment is never downgraded by a late callback."""
    _lock(db, payment)
    if payment.status == PaymentStatus.initiated:
        payment.status = status
        payment.failure_reason = (reason or "")[:300] or None
        db.commit()
    return payment


def cancel_subscription(db: Session, user: User, cancel: bool) -> Subscription:
    sub = current_subscription(db, user.id)
    if not sub:
        raise ApiError(404, "no_subscription", "You're on the Free plan, so there's nothing to cancel.")
    sub.cancel_at_period_end = cancel
    sub.canceled_at = datetime.now(UTC) if cancel else None
    db.commit()
    return sub


# ---------- reports ----------


def monthly_values(db: Session, subs: list[Subscription]) -> dict[uuid.UUID, float]:
    """What each subscription brings in per month, from the latest payment that paid for it (after coupons).
    Sponsored (scholarship) subscriptions bring in nothing."""
    ids = [s.id for s in subs if not s.sponsored]
    latest: dict[uuid.UUID, Payment] = {}
    if ids:
        for p in db.scalars(select(Payment).where(Payment.subscription_id.in_(ids), Payment.status == PaymentStatus.paid)
                            .order_by(Payment.paid_at)):
            latest[p.subscription_id] = p
    out = {}
    for s in subs:
        p = latest.get(s.id)
        out[s.id] = 0.0 if not p else (p.amount / 12 if p.billing_cycle == BillingCycle.yearly else float(p.amount))
    return out


def since(days: int) -> datetime:
    return datetime.now(UTC) - timedelta(days=days)
