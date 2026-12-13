"""Business & Revenue module, phase 1: plans, checkout, payment callbacks, invoices and the admin revenue view.

Students pay; teachers and admins never do (StudentUser). Financial views never read academic data.
"""

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.deps import AdminUser, CurrentUser, DbSession, StudentUser
from app.core.errors import ApiError
from app.core.rate_limit import client_ip, rate_limit
from app.models import AuditLog, Coupon, CouponRedemption, Expense, InstitutionLicense, Invoice, Partner, Payment, ScholarshipGrant, Subscription, SubscriptionPlan, User
from app.models.enums import ExpenseCategory, PaymentProvider, PaymentStatus, Role, SubscriptionStatus
from app.schemas.billing import (
    AdminPaymentOut,
    BillingMeOut,
    CheckoutIn,
    CheckoutOut,
    CouponIn,
    CouponOut,
    CouponUpdate,
    ExpenseIn,
    ExpenseOut,
    ExpenseUpdate,
    InstitutionCover,
    InvoiceOut,
    PaymentOut,
    PlanAdminOut,
    PlanBreakdown,
    PlanFeature,
    PlanIn,
    PlanLimits,
    PlanOut,
    PlanUpdate,
    QuoteIn,
    QuoteOut,
    RefundIn,
    RefundOut,
    ReportOut,
    RevenueOverviewOut,
    ScholarshipIn,
    ScholarshipOut,
    SubscriptionOut,
    TestCompleteIn,
)
from app.services import billing as svc
from app.services import revenue
from app.services.billing import aware

router = APIRouter(tags=["billing"])
admin_router = APIRouter(prefix="/admin", tags=["admin-billing"])


# ---------- shapes ----------


def plan_out(p: SubscriptionPlan) -> PlanOut:
    return PlanOut(
        id=str(p.id), slug=p.slug, name=p.name, tagline=p.tagline, price_monthly=p.price_monthly, price_yearly=p.price_yearly,
        currency=p.currency, features=[PlanFeature(**f) for f in (p.features or [])], limits=PlanLimits(**(p.limits or {})),
        contact_sales=p.contact_sales, highlight=p.highlight,
    )


def _active_counts(db) -> dict[uuid.UUID, int]:
    now = datetime.now(UTC)
    rows = db.execute(select(Subscription.plan_id, func.count()).where(
        Subscription.status == SubscriptionStatus.active, Subscription.current_period_end > now).group_by(Subscription.plan_id))
    return dict(rows.all())


def plan_admin_out(p: SubscriptionPlan, counts: dict[uuid.UUID, int]) -> PlanAdminOut:
    return PlanAdminOut(**plan_out(p).model_dump(), is_active=p.is_active, is_public=p.is_public, order_index=p.order_index,
                        active_subscribers=counts.get(p.id, 0))


def sub_out(db, s: Subscription) -> SubscriptionOut:
    sponsor = db.scalar(select(ScholarshipGrant.sponsor).where(ScholarshipGrant.subscription_id == s.id)) if s.sponsored else None
    return SubscriptionOut(id=str(s.id), plan=plan_out(s.plan), billing_cycle=s.billing_cycle, status=s.status,
                           current_period_start=aware(s.current_period_start), current_period_end=aware(s.current_period_end),
                           cancel_at_period_end=s.cancel_at_period_end, sponsored=s.sponsored, sponsor=sponsor)


def _invoice_ids(db, payment_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not payment_ids:
        return {}
    return {pid: str(iid) for pid, iid in db.execute(select(Invoice.payment_id, Invoice.id).where(Invoice.payment_id.in_(payment_ids)))}


def payment_out(p: Payment, invoice_id: str | None) -> dict:
    return dict(id=str(p.id), tran_id=p.tran_id, plan_name=p.item_name, product_slug=p.product.slug if p.product else None, billing_cycle=p.billing_cycle, amount=p.amount,
                list_amount=p.list_amount or p.amount, discount_amount=p.discount_amount, coupon_code=p.coupon.code if p.coupon else None,
                currency=p.currency, provider=p.provider, status=p.status, method=p.method, failure_reason=p.failure_reason,
                created_at=aware(p.created_at), paid_at=aware(p.paid_at), refunded_at=aware(p.refunded_at),
                refund_reason=p.refund_reason, invoice_id=invoice_id)


# ---------- public ----------


@router.get("/plans", response_model=list[PlanOut])
def list_plans(db: DbSession):
    q = select(SubscriptionPlan).where(SubscriptionPlan.is_active, SubscriptionPlan.is_public).order_by(SubscriptionPlan.order_index)
    return [plan_out(p) for p in db.scalars(q)]


# ---------- student ----------


@router.get("/billing/me", response_model=BillingMeOut)
def billing_me(user: StudentUser, db: DbSession):
    s = get_settings()
    sub = svc.current_subscription(db, user.id)
    plan = svc.effective_plan(db, user)
    from app.services.institutions import covering_license

    lic = covering_license(db, user)
    payments = db.scalars(select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(50)).all()
    inv = _invoice_ids(db, [p.id for p in payments])
    return BillingMeOut(
        plan=plan_out(plan) if plan else None, subscription=sub_out(db, sub) if sub else None,
        institution=InstitutionCover(institution_name=lic.institution.name, plan_name=lic.plan.name, ends_on=lic.ends_on) if lic else None,
        ai_daily_limit=svc.ai_daily_limit(db, user), payments=[PaymentOut(**payment_out(p, inv.get(p.id))) for p in payments],
        test_mode=s.payments_test_mode, payments_enabled=s.payments_enabled,
    )


@router.post("/subscriptions", response_model=CheckoutOut, status_code=201, dependencies=[Depends(rate_limit("checkout", 10, 60))])
def checkout(body: CheckoutIn, user: StudentUser, db: DbSession):
    plan = svc.plan_by_slug(db, body.plan_slug)
    if not plan:
        raise ApiError(404, "plan_not_found", "That plan doesn't exist.")
    payment, url = svc.start_checkout(db, user, plan, body.billing_cycle, body.coupon_code)
    return CheckoutOut(tran_id=payment.tran_id, checkout_url=url, provider=payment.provider)


@router.post("/billing/quote", response_model=QuoteOut, dependencies=[Depends(rate_limit("coupon", 20, 60))])
def get_quote(body: QuoteIn, user: StudentUser, db: DbSession):
    """Price preview with an optional coupon. Rate limited so codes can't be guessed by brute force."""
    plan = svc.plan_by_slug(db, body.plan_slug)
    if not plan:
        raise ApiError(404, "plan_not_found", "That plan doesn't exist.")
    q = svc.quote(db, user, plan, body.billing_cycle, body.coupon_code)
    return QuoteOut(plan_slug=plan.slug, billing_cycle=body.billing_cycle, list_amount=q.list_amount, discount_amount=q.discount,
                    amount=q.amount, coupon_code=q.coupon.code if q.coupon else None,
                    coupon_description=q.coupon.description if q.coupon else None)


@router.post("/subscriptions/cancel", response_model=SubscriptionOut)
def cancel(user: StudentUser, db: DbSession):
    return sub_out(db, svc.cancel_subscription(db, user, True))


@router.post("/subscriptions/resume", response_model=SubscriptionOut)
def resume(user: StudentUser, db: DbSession):
    return sub_out(db, svc.cancel_subscription(db, user, False))


def _own_payment(db, user: User, tran_id: str) -> Payment:
    p = db.scalar(select(Payment).where(Payment.tran_id == tran_id))
    if not p or p.user_id != user.id:
        raise ApiError(404, "payment_not_found", "Payment not found.")
    return p


@router.get("/payments/{tran_id}", response_model=PaymentOut)
def get_payment(tran_id: str, user: StudentUser, db: DbSession):
    p = _own_payment(db, user, tran_id)
    return PaymentOut(**payment_out(p, _invoice_ids(db, [p.id]).get(p.id)))


@router.post("/payments/{tran_id}/test-complete", response_model=PaymentOut)
def test_complete(tran_id: str, body: TestCompleteIn, user: StudentUser, db: DbSession):
    """The built-in test gateway's buttons. Only works while the test gateway is the configured provider."""
    p = _own_payment(db, user, tran_id)
    if p.provider != PaymentProvider.test or get_settings().payment_provider != "test":
        raise ApiError(400, "not_a_test_payment", "This payment goes through a real gateway.")
    if body.outcome == "paid":
        svc.check_can_buy(user)
        svc.mark_paid(db, p, method="Test card", details={"test": True})
    elif p.status == PaymentStatus.initiated:
        svc.mark_unpaid(db, p, PaymentStatus(body.outcome), "Declined at the test gateway" if body.outcome == "failed" else "Cancelled at the test gateway")
    else:
        raise ApiError(409, "payment_closed", "This payment is already closed.")
    return PaymentOut(**payment_out(p, _invoice_ids(db, [p.id]).get(p.id)))


@router.get("/billing/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: uuid.UUID, user: CurrentUser, db: DbSession):
    inv = db.get(Invoice, invoice_id)
    if not inv or (inv.user_id != user.id and (user.role != Role.admin or user.is_guest)):
        raise ApiError(404, "invoice_not_found", "Invoice not found.")
    p = db.get(Payment, inv.payment_id)
    return InvoiceOut(
        id=str(inv.id), number=inv.number, plan_name=inv.plan_name, billing_cycle=inv.billing_cycle, amount=inv.amount,
        currency=inv.currency, period_start=aware(inv.period_start), period_end=aware(inv.period_end), billed_name=inv.billed_name,
        billed_email=inv.billed_email, issued_at=aware(inv.issued_at), note=inv.note, tran_id=p.tran_id, provider=p.provider, method=p.method,
        list_amount=p.list_amount or p.amount, discount_amount=p.discount_amount, coupon_code=p.coupon.code if p.coupon else None,
        status=p.status, refunded_at=aware(p.refunded_at),
    )


# ---------- SSLCommerz callbacks (no session: the gateway posts them; validation is server-to-server) ----------


async def _form(request: Request) -> dict[str, str]:
    raw = (await request.body()).decode("utf-8", "replace")
    return dict(parse_qsl(raw, keep_blank_values=True))


@router.post("/payments/sslcommerz/return", include_in_schema=False)
async def sslcommerz_return(request: Request, db: DbSession, outcome: str = Query("fail", pattern="^(success|fail|cancel)$")):
    post = await _form(request)
    try:
        payment = await run_in_threadpool(svc.handle_sslcommerz_post, db, post, outcome)
    except ApiError:
        payment = None  # gateway unreachable: the page polls, and the IPN can still confirm it
    web = get_settings().web_app_url.rstrip("/")
    ref = payment.tran_id if payment else post.get("tran_id", "")[:30]
    return RedirectResponse(f"{web}/billing?payment={ref}", status_code=303)


@router.post("/payments/webhook", include_in_schema=False)
async def sslcommerz_ipn(request: Request, db: DbSession):
    post = await _form(request)
    await run_in_threadpool(svc.handle_sslcommerz_post, db, post, "ipn")
    return {"ok": True}


# ---------- admin ----------


def _audit(db, request: Request, actor: User, action: str, plan: SubscriptionPlan, details: dict | None = None) -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target_type="plan", target_id=str(plan.id), details=details or {}, ip=client_ip(request)))


@admin_router.get("/plans", response_model=list[PlanAdminOut])
def admin_plans(admin: AdminUser, db: DbSession):
    counts = _active_counts(db)
    return [plan_admin_out(p, counts) for p in db.scalars(select(SubscriptionPlan).order_by(SubscriptionPlan.order_index))]


@admin_router.post("/plans", response_model=PlanAdminOut, status_code=201)
def admin_create_plan(body: PlanIn, request: Request, admin: AdminUser, db: DbSession):
    if svc.plan_by_slug(db, body.slug):
        raise ApiError(409, "plan_exists", "A plan with this slug already exists.", details=[{"field": "slug", "message": "Already in use"}])
    data = body.model_dump()
    data["features"] = [f.model_dump() for f in body.features]
    data["limits"] = body.limits.model_dump(exclude_none=True)
    plan = SubscriptionPlan(**data)
    db.add(plan)
    db.flush()
    _audit(db, request, admin, "plan.create", plan, {"slug": plan.slug})
    db.commit()
    return plan_admin_out(plan, {})


@admin_router.patch("/plans/{plan_id}", response_model=PlanAdminOut)
def admin_update_plan(plan_id: uuid.UUID, body: PlanUpdate, request: Request, admin: AdminUser, db: DbSession):
    plan = db.get(SubscriptionPlan, plan_id)
    if not plan:
        raise ApiError(404, "plan_not_found", "Plan not found.")
    changes = body.model_dump(exclude_unset=True)
    if plan.slug == svc.FREE_SLUG and (changes.get("is_active") is False or changes.get("price_monthly") or changes.get("price_yearly")):
        raise ApiError(400, "free_plan_locked", "The Free plan must stay active and free.")
    if "features" in changes:
        changes["features"] = [f.model_dump() for f in body.features or []]
    if "limits" in changes:
        changes["limits"] = (body.limits or PlanLimits()).model_dump(exclude_none=True)
    before = {k: getattr(plan, k) for k in changes}
    for k, v in changes.items():
        setattr(plan, k, v)
    _audit(db, request, admin, "plan.update", plan, {"slug": plan.slug, "changed": sorted(k for k in changes if before[k] != changes[k])})
    db.commit()
    return plan_admin_out(plan, _active_counts(db))


@admin_router.get("/payments", response_model=list[AdminPaymentOut])
def admin_payments(admin: AdminUser, db: DbSession, status: PaymentStatus | None = None,
                   limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    q = select(Payment, User.full_name, User.email).join(User, User.id == Payment.user_id).order_by(Payment.created_at.desc())
    if status:
        q = q.where(Payment.status == status)
    rows = db.execute(q.limit(limit).offset(offset)).all()
    inv = _invoice_ids(db, [p.id for p, _, _ in rows])
    return [AdminPaymentOut(**payment_out(p, inv.get(p.id)), user_name=name, user_email=email) for p, name, email in rows]


@admin_router.get("/revenue/overview", response_model=RevenueOverviewOut)
def revenue_overview(admin: AdminUser, db: DbSession):
    s = get_settings()
    now = datetime.now(UTC)
    month_ago = now - timedelta(days=30)
    k = revenue.kpis(db)

    today = revenue.local_day(now)
    daily: dict[str, int] = {(today - timedelta(days=29 - i)).isoformat(): 0 for i in range(30)}
    for amount, paid_at in db.execute(select(Payment.amount, Payment.paid_at).where(
            Payment.status == PaymentStatus.paid, Payment.paid_at >= now - timedelta(days=31))):
        key = revenue.local_day(paid_at).isoformat()
        if key in daily:
            daily[key] += amount
    for amount, paid_at in db.execute(select(InstitutionLicense.amount, InstitutionLicense.paid_at).where(
            InstitutionLicense.paid_at >= now - timedelta(days=31))):
        key = revenue.local_day(paid_at).isoformat()
        if key in daily:
            daily[key] += amount

    by_plan = revenue.monthly_value_by_plan(db)
    plans = db.scalars(select(SubscriptionPlan).order_by(SubscriptionPlan.order_index)).all()
    total = int(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == PaymentStatus.paid)) or 0)
    total += int(db.scalar(select(func.coalesce(func.sum(InstitutionLicense.amount), 0)).where(InstitutionLicense.paid_at.is_not(None))) or 0)
    return RevenueOverviewOut(
        currency="BDT", test_mode=s.payments_test_mode, provider=s.payment_provider, total_revenue=total,
        active_subscribers=k["paying_subscribers"] + k["sponsored_subscribers"],
        paid_transactions=int(db.scalar(select(func.count()).select_from(Payment).where(
            Payment.status.in_([PaymentStatus.paid, PaymentStatus.refunded]))) or 0),
        failed_transactions_30d=int(db.scalar(select(func.count()).select_from(Payment).where(
            Payment.status.in_([PaymentStatus.failed, PaymentStatus.canceled]), Payment.created_at >= month_ago)) or 0),
        plans=[PlanBreakdown(slug=p.slug, name=p.name, active_subscribers=by_plan.get(p.id, (0, 0))[0],
                             mrr=round(by_plan.get(p.id, (0, 0.0))[1])) for p in plans],
        daily_revenue=[{"date": d, "amount": a} for d, a in daily.items()],
        **{key: k[key] for key in ("revenue_30d", "mrr", "arr", "arpu", "paying_subscribers", "sponsored_subscribers",
                                   "conversion_rate", "churn_rate_30d", "new_paying_30d", "cac_30d", "ltv", "refunds_30d", "one_off_revenue_30d",
                                   "discounts_30d", "expenses_30d", "gross_profit_30d", "ai_cost_per_student_30d", "students",
                                   "student_mrr", "institution_mrr", "institutions_active", "licensed_seats", "seats_used",
                                   "licenses_unpaid", "licenses_expiring_30d", "institution_revenue_30d", "partners_active")},
    )


# ---------- admin: refunds ----------


def _audit_any(db, request: Request, actor: User, action: str, target_type: str, target_id: str, details: dict | None = None) -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target_type=target_type, target_id=target_id, details=details or {},
                    ip=client_ip(request)))


@admin_router.post("/payments/{payment_id}/refund", response_model=RefundOut)
def refund_payment(payment_id: uuid.UUID, body: RefundIn, request: Request, admin: AdminUser, db: DbSession):
    p = db.get(Payment, payment_id)
    if not p:
        raise ApiError(404, "payment_not_found", "Payment not found.")
    _audit_any(db, request, admin, "payment.refund", "payment", str(p.id), {"tran_id": p.tran_id, "amount": p.amount, "reason": body.reason})
    manual = svc.refund(db, p, admin, body.reason)
    u = db.get(User, p.user_id)
    inv = _invoice_ids(db, [p.id]).get(p.id)
    return RefundOut(payment=AdminPaymentOut(**payment_out(p, inv), user_name=u.full_name, user_email=u.email), manual_refund_required=manual)


# ---------- admin: coupons ----------


def coupon_out(db, c: Coupon) -> CouponOut:
    n, total = db.execute(select(func.count(), func.coalesce(func.sum(CouponRedemption.discount_amount), 0))
                          .where(CouponRedemption.coupon_id == c.id)).one()
    return CouponOut(id=str(c.id), code=c.code, description=c.description, kind=c.kind, value=c.value,
                     plan_slugs=list(c.plan_slugs or []), cycles=list(c.cycles or []), max_redemptions=c.max_redemptions,
                     per_user_limit=c.per_user_limit, starts_at=aware(c.starts_at), ends_at=aware(c.ends_at), is_active=c.is_active,
                     redemptions=n, discount_total=int(total), created_at=aware(c.created_at))


@admin_router.get("/coupons", response_model=list[CouponOut])
def list_coupons(admin: AdminUser, db: DbSession):
    return [coupon_out(db, c) for c in db.scalars(select(Coupon).order_by(Coupon.created_at.desc()))]


@admin_router.post("/coupons", response_model=CouponOut, status_code=201)
def create_coupon(body: CouponIn, request: Request, admin: AdminUser, db: DbSession):
    if db.scalar(select(Coupon).where(Coupon.code == body.code)):
        raise ApiError(409, "coupon_exists", "A coupon with this code already exists.", details=[{"field": "code", "message": "Already in use"}])
    data = body.model_dump()
    data["cycles"] = [c.value for c in body.cycles]
    c = Coupon(**data, created_by=admin.id)
    db.add(c)
    db.flush()
    _audit_any(db, request, admin, "coupon.create", "coupon", str(c.id), {"code": c.code, "kind": c.kind.value, "value": c.value})
    db.commit()
    return coupon_out(db, c)


@admin_router.patch("/coupons/{coupon_id}", response_model=CouponOut)
def update_coupon(coupon_id: uuid.UUID, body: CouponUpdate, request: Request, admin: AdminUser, db: DbSession):
    c = db.get(Coupon, coupon_id)
    if not c:
        raise ApiError(404, "coupon_not_found", "Coupon not found.")
    changes = body.model_dump(exclude_unset=True)
    if "cycles" in changes:
        changes["cycles"] = [x.value for x in body.cycles or []]
    for k, v in changes.items():
        setattr(c, k, v)
    if c.starts_at and c.ends_at and aware(c.ends_at) <= aware(c.starts_at):
        raise ApiError(400, "invalid_dates", "The end date must be after the start date.")
    _audit_any(db, request, admin, "coupon.update", "coupon", str(c.id), {"code": c.code, "changed": sorted(changes)})
    db.commit()
    return coupon_out(db, c)


# ---------- admin: scholarships ----------


def scholarship_out(db, g: ScholarshipGrant) -> ScholarshipOut:
    u = db.get(User, g.user_id)
    sub = db.get(Subscription, g.subscription_id) if g.subscription_id else None
    end = aware(sub.ended_at or sub.current_period_end) if sub else None
    status = "revoked" if g.revoked_at else ("active" if sub and sub.status == SubscriptionStatus.active and end and end > datetime.now(UTC) else "ended")
    return ScholarshipOut(id=str(g.id), student_name=u.full_name, student_email=u.email, plan_name=g.plan.name, months=g.months,
                          sponsor=g.sponsor, partner_id=str(g.partner_id) if g.partner_id else None, note=g.note, starts_at=aware(sub.current_period_start) if sub else None, ends_at=end,
                          status=status, created_at=aware(g.created_at))


@admin_router.get("/scholarships", response_model=list[ScholarshipOut])
def list_scholarships(admin: AdminUser, db: DbSession):
    return [scholarship_out(db, g) for g in db.scalars(select(ScholarshipGrant).order_by(ScholarshipGrant.created_at.desc()).limit(200))]


@admin_router.post("/scholarships", response_model=ScholarshipOut, status_code=201)
def grant_scholarship(body: ScholarshipIn, request: Request, admin: AdminUser, db: DbSession):
    student = db.scalar(select(User).where(User.email == body.email.lower()))
    if not student:
        raise ApiError(404, "user_not_found", "No account uses that email.", details=[{"field": "email", "message": "No account uses this email"}])
    plan = svc.plan_by_slug(db, body.plan_slug)
    if not plan:
        raise ApiError(404, "plan_not_found", "That plan doesn't exist.")
    partner = None
    if body.partner_id:
        try:
            partner = db.get(Partner, uuid.UUID(body.partner_id))
        except ValueError:
            partner = None
        if not partner:
            raise ApiError(404, "partner_not_found", "Partner not found.", details=[{"field": "partner_id", "message": "Pick a partner"}])
    g = svc.grant_scholarship(db, admin, student, plan, body.months, partner.name if partner else body.sponsor, body.note)
    if partner:
        g.partner_id = partner.id
    _audit_any(db, request, admin, "scholarship.grant", "user", str(student.id),
               {"plan": plan.slug, "months": body.months, "sponsor": g.sponsor})
    db.commit()
    return scholarship_out(db, g)


@admin_router.post("/scholarships/{grant_id}/revoke", response_model=ScholarshipOut)
def revoke_scholarship(grant_id: uuid.UUID, request: Request, admin: AdminUser, db: DbSession):
    g = db.get(ScholarshipGrant, grant_id)
    if not g:
        raise ApiError(404, "scholarship_not_found", "Scholarship not found.")
    _audit_any(db, request, admin, "scholarship.revoke", "user", str(g.user_id), {"grant": str(g.id)})
    svc.revoke_scholarship(db, g)
    return scholarship_out(db, g)


# ---------- admin: expenses ----------


def expense_out(e: Expense) -> ExpenseOut:
    return ExpenseOut(id=str(e.id), category=e.category, description=e.description, vendor=e.vendor, amount=e.amount,
                      incurred_on=e.incurred_on, created_at=aware(e.created_at))


@admin_router.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(admin: AdminUser, db: DbSession, category: ExpenseCategory | None = None,
                  limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    q = select(Expense).order_by(Expense.incurred_on.desc(), Expense.created_at.desc())
    if category:
        q = q.where(Expense.category == category)
    return [expense_out(e) for e in db.scalars(q.limit(limit).offset(offset))]


@admin_router.post("/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(body: ExpenseIn, request: Request, admin: AdminUser, db: DbSession):
    e = Expense(**body.model_dump(), created_by=admin.id)
    db.add(e)
    db.flush()
    _audit_any(db, request, admin, "expense.create", "expense", str(e.id), {"category": e.category.value, "amount": e.amount})
    db.commit()
    return expense_out(e)


@admin_router.patch("/expenses/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: uuid.UUID, body: ExpenseUpdate, request: Request, admin: AdminUser, db: DbSession):
    e = db.get(Expense, expense_id)
    if not e:
        raise ApiError(404, "expense_not_found", "Expense not found.")
    changes = body.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(e, k, v)
    _audit_any(db, request, admin, "expense.update", "expense", str(e.id), {"changed": sorted(changes)})
    db.commit()
    return expense_out(e)


@admin_router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: uuid.UUID, request: Request, admin: AdminUser, db: DbSession):
    e = db.get(Expense, expense_id)
    if not e:
        raise ApiError(404, "expense_not_found", "Expense not found.")
    _audit_any(db, request, admin, "expense.delete", "expense", str(e.id), {"category": e.category.value, "amount": e.amount,
                                                                          "description": e.description})
    db.delete(e)
    db.commit()
    return Response(status_code=204)


# ---------- admin: financial reports ----------


def _report_params(period: str, year: int | None) -> tuple[str, int]:
    return period, year or revenue.local_day(datetime.now(UTC)).year


@admin_router.get("/revenue/reports", response_model=ReportOut)
def revenue_report(admin: AdminUser, db: DbSession, period: str = Query("monthly", pattern="^(monthly|quarterly|annual)$"),
                   year: int | None = Query(None, ge=2020, le=2100)):
    return revenue.report(db, *_report_params(period, year))


@admin_router.get("/revenue/reports.csv")
def revenue_report_csv(admin: AdminUser, db: DbSession, period: str = Query("monthly", pattern="^(monthly|quarterly|annual)$"),
                       year: int | None = Query(None, ge=2020, le=2100)):
    kind, y = _report_params(period, year)
    body = revenue.report_csv(revenue.report(db, kind, y))
    return Response(body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="iccheghuri-{kind}-report-{y}.csv"'})
