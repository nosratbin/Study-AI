"""Business & Revenue module, phase 1: plans, entitlements, checkout, payment gateways and activation.

Payments are one-off: the student pays for a month or a year and nothing is charged again by itself (no card on file),
so renewing is paying again. Paying for the plan you already have extends it; paying for another plan replaces the
current one from today (no proration in phase 1).

Gateways
- test: the built-in test gateway. The web app shows a checkout page where the student picks pay, fail or cancel.
  No money moves. Default, so the whole flow works offline and in tests.
- sslcommerz: SSLCommerz hosted checkout (sandbox unless SSLCOMMERZ_SANDBOX=false). A payment only counts once the
  validation API confirms it server-to-server (status VALID/VALIDATED, same tran_id, amount and currency), following
  the official library (github.com/sslcommerz/SSLCommerz-PHP, SslCommerzNotification::validate). Browser callbacks
  and the IPN carry no authority on their own.
"""

import calendar
import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.models import Coupon, CouponRedemption, Invoice, Payment, ScholarshipGrant, Subscription, SubscriptionPlan, User
from app.models.enums import BillingCycle, CouponKind, PaymentProvider, PaymentStatus, Role, SubscriptionStatus
from app.services.notify import notify

FREE_SLUG = "free"
SSLCOMMERZ_MIN_AMOUNT = 10  # BDT, the gateway's lower limit
PAID_STATUSES = {"VALID", "VALIDATED"}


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


def plan_allows(db: Session, user: User, flag: str) -> bool:
    """A yes/no plan feature kept in `limits` (advanced_assessments, learning_analytics, priority_reviews)."""
    plan = effective_plan(db, user)
    return bool(plan and (plan.limits or {}).get(flag))


def ai_daily_limit(db: Session, user: User) -> int:
    """AI Tutor messages a day: the plan's limit, never above the global AI_MESSAGES_PER_DAY cap. Staff use the cap."""
    s = get_settings()
    cap = s.ai_messages_per_day
    if user.is_guest:
        return min(cap, s.guest_ai_messages_per_day)
    if user.role != Role.student:
        return cap
    plan = effective_plan(db, user)
    limit = (plan.limits or {}).get("ai_messages_per_day") if plan else None
    return min(cap, int(limit)) if isinstance(limit, int) and limit > 0 else cap


# ---------- checkout ----------


def new_tran_id() -> str:
    return "IG" + secrets.token_hex(8).upper()  # 18 chars; SSLCommerz allows 30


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
    if amount < SSLCOMMERZ_MIN_AMOUNT:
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
    if list_amount - discount < SSLCOMMERZ_MIN_AMOUNT:
        # The gateway can't take less than 10 BDT. Free access goes through scholarships instead.
        discount = list_amount - SSLCOMMERZ_MIN_AMOUNT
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
    """Fill in the price and gateway for a new plan or product payment, then start the gateway session."""
    s = get_settings()
    payment.user_id, payment.amount, payment.list_amount, payment.discount_amount = user.id, q.amount, q.list_amount, q.discount
    payment.coupon_id = q.coupon.id if q.coupon else None
    payment.provider, payment.tran_id, payment.details = PaymentProvider(s.payment_provider), new_tran_id(), {}
    db.add(payment)
    db.flush()
    db.refresh(payment)  # load plan/product for the gateway's product name
    if payment.provider == PaymentProvider.sslcommerz:
        try:
            url = _sslcommerz_session(user, payment)
        except ApiError:
            db.commit()  # keep the failed attempt (and its reason) for support
            raise
    else:
        url = f"{s.web_app_url.rstrip('/')}/billing/checkout/{payment.tran_id}"
    db.commit()
    return payment, url


# ---------- activation ----------


def mark_paid(db: Session, payment: Payment, *, provider_ref: str | None = None, bank_tran_id: str | None = None,
              method: str | None = None, details: dict | None = None) -> Payment:
    """Turn a confirmed payment into a subscription period and an invoice. Idempotent: a payment activates once."""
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
        _invoice(db, payment, user, now, now, now)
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
    _invoice(db, payment, user, now, start, period_end(start, payment.billing_cycle))
    notify(db, payment.user_id, f"You're on {plan.name}",
           f"Payment of ৳{payment.amount:,} received. Your invoice is ready.", kind="info", link="/billing")
    db.commit()
    return payment


def _invoice(db: Session, payment: Payment, user: User, now: datetime, start: datetime, end: datetime) -> None:
    db.add(Invoice(
        number=f"INV-{now:%Y%m}-{payment.tran_id[-8:]}", user_id=payment.user_id, payment_id=payment.id,
        plan_name=payment.item_name, billing_cycle=payment.billing_cycle, amount=payment.amount, currency=payment.currency,
        period_start=start, period_end=end, billed_name=user.full_name, billed_email=user.email, issued_at=now,
        note="Test payment: no money was charged." if get_settings().payments_test_mode else None,
    ))


def refund(db: Session, payment: Payment, admin: User, reason: str) -> bool:
    """Refund a paid payment and take back the period it bought. Returns True when the money must be returned by hand
    in the gateway's merchant panel (SSLCommerz); the test gateway has nothing to return."""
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
    return payment.provider == PaymentProvider.sslcommerz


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


# ---------- SSLCommerz ----------


@dataclass
class _Gateway:
    domain: str
    store_id: str
    store_password: str


def _gw() -> _Gateway:
    s = get_settings()
    domain = "https://sandbox.sslcommerz.com" if s.sslcommerz_sandbox else "https://securepay.sslcommerz.com"
    return _Gateway(domain, s.sslcommerz_store_id, s.sslcommerz_store_password)


def _client() -> httpx.Client:
    """Overridden in tests with an httpx.MockTransport."""
    return httpx.Client(timeout=30)


def _callback_base() -> str:
    s = get_settings()
    return (s.payment_callback_base_url or s.web_app_url).rstrip("/") + s.api_prefix


def _sslcommerz_session(user: User, payment: Payment) -> str:
    gw, base = _gw(), _callback_base()
    profile = user.student_profile
    data = {
        "store_id": gw.store_id, "store_passwd": gw.store_password,
        "total_amount": f"{payment.amount:.2f}", "currency": payment.currency, "tran_id": payment.tran_id,
        "success_url": f"{base}/payments/sslcommerz/return?outcome=success",
        "fail_url": f"{base}/payments/sslcommerz/return?outcome=fail",
        "cancel_url": f"{base}/payments/sslcommerz/return?outcome=cancel",
        "ipn_url": f"{base}/payments/webhook",
        # The gateway asks for an address and phone; we don't collect them, so neutral placeholders go instead.
        "cus_name": user.full_name[:50], "cus_email": user.email[:50], "cus_add1": (profile.district if profile and profile.district else "Bangladesh")[:50],
        "cus_city": (profile.district if profile and profile.district else "Dhaka")[:50], "cus_postcode": "1000",
        "cus_country": "Bangladesh", "cus_phone": "01700000000",
        "shipping_method": "NO", "num_of_item": "1",
        "product_name": f"IccheGhuri {payment.item_name}{f' ({payment.billing_cycle.value})' if payment.billing_cycle else ''}"[:255],
        "product_category": "education", "product_profile": "non-physical-goods",
        "value_a": str(payment.id),
    }
    try:
        with _client() as c:
            r = c.post(f"{gw.domain}/gwprocess/v4/api.php", data=data)
        body = r.json()
    except (httpx.HTTPError, ValueError):
        payment.status = PaymentStatus.failed
        payment.failure_reason = "Could not reach the payment gateway."
        raise ApiError(502, "gateway_unreachable", "We couldn't reach the payment gateway. Please try again in a minute.")
    url = body.get("GatewayPageURL")
    if body.get("status") != "SUCCESS" or not url:
        payment.status = PaymentStatus.failed
        payment.failure_reason = str(body.get("failedreason") or "Gateway refused the session")[:300]
        raise ApiError(502, "gateway_error", "The payment gateway couldn't start checkout. Please try again.")
    payment.details = {"sessionkey": body.get("sessionkey")}
    return url


def verify_sign(post: dict[str, str], store_password: str) -> bool:
    """SSLCommerz callback signature: md5 over the `verify_key` fields plus md5(store password), sorted by key."""
    sign, keys = post.get("verify_sign"), post.get("verify_key")
    if not sign or not keys:
        return False
    fields = {k: post[k] for k in keys.split(",") if k in post}
    fields["store_passwd"] = hashlib.md5(store_password.encode()).hexdigest()
    raw = "&".join(f"{k}={v}" for k, v in sorted(fields.items()))
    return secrets.compare_digest(hashlib.md5(raw.encode()).hexdigest(), sign)


def sslcommerz_validate(db: Session, payment: Payment, val_id: str) -> Payment:
    """Ask SSLCommerz whether `val_id` really paid this payment, then activate or fail it."""
    gw = _gw()
    try:
        with _client() as c:
            r = c.get(f"{gw.domain}/validator/api/validationserverAPI.php",
                      params={"val_id": val_id, "store_id": gw.store_id, "store_passwd": gw.store_password, "v": 1, "format": "json"})
        v = r.json()
    except (httpx.HTTPError, ValueError):
        # Leave it initiated: the IPN or the student's retry can still confirm it.
        raise ApiError(502, "gateway_unreachable", "We couldn't confirm the payment with the gateway yet.")
    status = str(v.get("status", ""))
    try:
        amount_ok = abs(float(v.get("amount", 0)) - payment.amount) < 1
    except (TypeError, ValueError):
        amount_ok = False
    if status in PAID_STATUSES and v.get("tran_id") == payment.tran_id and amount_ok and v.get("currency_type", "BDT") == payment.currency:
        keep = {k: v.get(k) for k in ("risk_level", "risk_title", "validated_on", "card_brand") if v.get(k) is not None}
        return mark_paid(db, payment, provider_ref=val_id, bank_tran_id=v.get("bank_tran_id"), method=v.get("card_type"), details=keep)
    reason = "Payment details did not match" if status in PAID_STATUSES else f"Gateway status {status or 'unknown'}"
    return mark_unpaid(db, payment, PaymentStatus.failed, reason)


def handle_sslcommerz_post(db: Session, post: dict[str, str], outcome: str) -> Payment | None:
    """Browser return (success/fail/cancel) or IPN. Unknown tran_ids are ignored."""
    payment = db.scalar(select(Payment).where(Payment.tran_id == post.get("tran_id", "")))
    if not payment or payment.provider != PaymentProvider.sslcommerz:
        return None
    if outcome in ("success", "ipn") and post.get("val_id"):
        if post.get("verify_sign") and not verify_sign(post, _gw().store_password):
            return mark_unpaid(db, payment, PaymentStatus.failed, "Gateway signature did not match")
        return sslcommerz_validate(db, payment, post["val_id"])
    if outcome == "cancel":
        return mark_unpaid(db, payment, PaymentStatus.canceled, "Cancelled at the gateway")
    return mark_unpaid(db, payment, PaymentStatus.failed, post.get("error") or "Payment failed at the gateway")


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
