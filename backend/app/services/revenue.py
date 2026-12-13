"""Business & Revenue phase 2: revenue analytics (KPIs) and financial reports (P&L by month, quarter or year).

Financial data only. Nothing here reads learning progress, assessments, AI conversations or MindCare.
Periods are Bangladesh calendar days (UTC+6, no daylight saving).

Definitions (all amounts BDT)
- Net revenue: payments still `paid`. Gross adds payments later refunded; refunds are counted when they happen.
- MRR: each active, non-sponsored subscription's latest payment per month (yearly / 12). ARR = MRR x 12.
- ARPU: MRR / paying subscribers.
- Conversion: students who ever paid / all (non-guest) students.
- Churn (30 days): paying students whose paid access ended in the window and who have no active plan now,
  over those plus students paying now.
- CAC: marketing expenses / new paying students, over the same 30 days.
- LTV: ARPU / monthly churn.
- AI cost per student: AI API expenses (30 days) / all students.
- One-off sales (phase 5): academies, verified certificates and project evaluations count in revenue and P&L
  ("one_off" is part of gross), never in MRR, ARR or ARPU.
- Institutions (phase 3): a paid licence counts as revenue on the day it is paid. Its MRR is the contract amount
  over the term in months, while the licence runs. Total MRR = student MRR + institution MRR; ARPU stays per
  paying student.
"""

import calendar
import csv
import io
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Expense, InstitutionLicense, Partner, Payment, Subscription, User
from app.models.enums import ExpenseCategory, PartnerStatus, PaymentStatus, Role, SubscriptionStatus
from app.services.billing import aware, monthly_values

DHAKA = timezone(timedelta(hours=6))


def local_day(dt: datetime) -> date:
    return aware(dt).astimezone(DHAKA).date()


def day_start(d: date) -> datetime:
    """Midnight in Dhaka, as an aware datetime."""
    return datetime(d.year, d.month, d.day, tzinfo=DHAKA)


def pct(part: float, whole: float) -> float | None:
    return round(100 * part / whole, 1) if whole else None


# ---------- KPIs ----------


def kpis(db: Session) -> dict:
    now = datetime.now(UTC)
    window = now - timedelta(days=30)

    active = db.scalars(select(Subscription).where(Subscription.status == SubscriptionStatus.active,
                                                   Subscription.current_period_end > now)).all()
    values = monthly_values(db, list(active))
    paying_now = {s.user_id for s in active if not s.sponsored}
    student_mrr = sum(values.values())
    arpu = student_mrr / len(paying_now) if paying_now else 0.0
    inst = institution_kpis(db, window)
    mrr = student_mrr + inst["institution_mrr_exact"]

    # Paid access that ended in the window: ended early (cancel/refund) or ran out (expiry is marked lazily).
    ended = db.scalars(select(Subscription).where(Subscription.sponsored.is_(False), or_(
        Subscription.ended_at >= window,
        (Subscription.status == SubscriptionStatus.active) & (Subscription.current_period_end <= now)
        & (Subscription.current_period_end >= window),
    ))).all()
    churned = {s.user_id for s in ended} - {s.user_id for s in active}
    churn = len(churned) / (len(paying_now) + len(churned)) if (paying_now or churned) else 0.0

    students = db.scalar(select(func.count()).select_from(User).where(User.role == Role.student, User.is_guest.is_(False))) or 0
    payers = db.scalar(select(func.count(func.distinct(Payment.user_id))).where(
        Payment.status.in_([PaymentStatus.paid, PaymentStatus.refunded]))) or 0

    first_paid = (select(Payment.user_id, func.min(Payment.paid_at).label("first"))
                  .where(Payment.paid_at.is_not(None)).group_by(Payment.user_id).subquery())
    new_payers = db.scalar(select(func.count()).select_from(first_paid).where(first_paid.c.first >= window)) or 0

    def spent(*cats: ExpenseCategory) -> int:
        q = select(func.coalesce(func.sum(Expense.amount), 0)).where(Expense.incurred_on >= local_day(window))
        if cats:
            q = q.where(Expense.category.in_(cats))
        return int(db.scalar(q) or 0)

    revenue_30d = int(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(
        Payment.status == PaymentStatus.paid, Payment.paid_at >= window)) or 0) + inst["institution_revenue_30d"]
    refunds_30d = int(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(
        Payment.status == PaymentStatus.refunded, Payment.refunded_at >= window)) or 0)
    one_off_30d = int(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(
        Payment.status == PaymentStatus.paid, Payment.paid_at >= window, Payment.product_id.is_not(None))) or 0)
    discounts_30d = int(db.scalar(select(func.coalesce(func.sum(Payment.discount_amount), 0)).where(
        Payment.status.in_([PaymentStatus.paid, PaymentStatus.refunded]), Payment.paid_at >= window)) or 0)
    expenses_30d, marketing, ai = spent(), spent(ExpenseCategory.marketing), spent(ExpenseCategory.ai_api)
    sponsored = sum(1 for s in active if s.sponsored)

    return {
        "mrr": round(mrr), "arr": round(mrr) * 12, "arpu": round(arpu),
        "paying_subscribers": len(paying_now), "sponsored_subscribers": sponsored,
        "conversion_rate": pct(payers, students), "churn_rate_30d": round(churn * 100, 1),
        "new_paying_30d": new_payers,
        "cac_30d": round(marketing / new_payers) if new_payers else None,
        "ltv": round(arpu / churn) if churn and arpu else None,
        "revenue_30d": revenue_30d, "one_off_revenue_30d": one_off_30d, "refunds_30d": refunds_30d, "discounts_30d": discounts_30d,
        "expenses_30d": expenses_30d, "gross_profit_30d": revenue_30d - expenses_30d,
        "ai_cost_per_student_30d": round(ai / students, 2) if students else None,
        "students": students, "student_mrr": round(student_mrr),
        **{k: v for k, v in inst.items() if k != "institution_mrr_exact"},
    }


def institution_kpis(db: Session, window: datetime) -> dict:
    from app.services.institutions import monthly_value, seat_counts, today

    on = today()
    running = db.scalars(select(InstitutionLicense).where(
        InstitutionLicense.canceled_at.is_(None), InstitutionLicense.starts_on <= on, InstitutionLicense.ends_on >= on)).all()
    current: dict[uuid.UUID, InstitutionLicense] = {}
    for lic in running:  # one licence per institution: the latest to start
        if lic.institution_id not in current or lic.starts_on > current[lic.institution_id].starts_on:
            current[lic.institution_id] = lic
    mrr = sum(monthly_value(lic) for lic in current.values())
    used = seat_counts(db, list(current))
    soon = on + timedelta(days=30)
    return {
        "institution_mrr_exact": mrr, "institution_mrr": round(mrr),
        "institutions_active": len(current),
        "licensed_seats": sum(lic.seats for lic in current.values()),
        "seats_used": sum(min(used.get(i, 0), lic.seats) for i, lic in current.items()),
        "licenses_unpaid": sum(1 for lic in current.values() if not lic.paid_at),
        "licenses_expiring_30d": sum(1 for lic in current.values() if lic.ends_on <= soon),
        "institution_revenue_30d": int(db.scalar(select(func.coalesce(func.sum(InstitutionLicense.amount), 0)).where(
            InstitutionLicense.paid_at >= window)) or 0),
        "partners_active": db.scalar(select(func.count()).select_from(Partner).where(Partner.status == PartnerStatus.active)) or 0,
    }


def monthly_value_by_plan(db: Session) -> dict[uuid.UUID, tuple[int, float]]:
    """Per plan: (active subscribers including sponsored, MRR)."""
    now = datetime.now(UTC)
    active = db.scalars(select(Subscription).where(Subscription.status == SubscriptionStatus.active,
                                                   Subscription.current_period_end > now)).all()
    values = monthly_values(db, list(active))
    out: dict[uuid.UUID, list] = defaultdict(lambda: [0, 0.0])
    for s in active:
        out[s.plan_id][0] += 1
        out[s.plan_id][1] += values[s.id]
    return {k: (v[0], v[1]) for k, v in out.items()}


# ---------- reports ----------


@dataclass
class Period:
    label: str
    start: date  # inclusive
    end: date  # exclusive
    gross: int = 0
    refunds: int = 0
    discounts: int = 0
    institutions: int = 0  # licence payments, included in gross
    one_off: int = 0  # product sales (phase 5), included in gross
    transactions: int = 0
    new_paying: int = 0
    expenses: dict[str, int] = field(default_factory=lambda: {c.value: 0 for c in ExpenseCategory})

    def row(self) -> dict:
        net = self.gross - self.refunds
        spent = sum(self.expenses.values())
        return {
            "label": self.label, "start": self.start.isoformat(), "end": (self.end - timedelta(days=1)).isoformat(),
            "gross_revenue": self.gross, "institution_revenue": self.institutions, "one_off_revenue": self.one_off, "refunds": self.refunds, "net_revenue": net, "discounts": self.discounts,
            "transactions": self.transactions, "new_paying_students": self.new_paying,
            "expenses": self.expenses, "total_expenses": spent, "profit": net - spent, "margin": pct(net - spent, net),
        }


def periods(kind: str, year: int, today: date) -> list[Period]:
    if kind == "monthly":
        return [Period(f"{calendar.month_abbr[m]} {year}", date(year, m, 1), date(year + (m == 12), m % 12 + 1, 1)) for m in range(1, 13)]
    if kind == "quarterly":
        return [Period(f"Q{q} {year}", date(year, 3 * q - 2, 1), date(year + (q == 4), (3 * q) % 12 + 1, 1)) for q in range(1, 5)]
    return [Period(str(y), date(y, 1, 1), date(y + 1, 1, 1)) for y in range(year - 4, year + 1)]  # annual: five years


def report(db: Session, kind: str, year: int) -> dict:
    today = local_day(datetime.now(UTC))
    rows = fill(db, periods(kind, year, today))
    out = [p.row() for p in rows]
    keys = ("gross_revenue", "institution_revenue", "one_off_revenue", "refunds", "net_revenue", "discounts", "transactions", "new_paying_students", "total_expenses", "profit")
    totals = {k: sum(r[k] for r in out) for k in keys}
    totals["expenses"] = {c.value: sum(r["expenses"][c.value] for r in out) for c in ExpenseCategory}
    totals["margin"] = pct(totals["profit"], totals["net_revenue"])
    return {"period": kind, "year": year, "currency": "BDT", "rows": out, "totals": totals}


def fill(db: Session, rows: list[Period]) -> list[Period]:
    """Add payments, licence payments, refunds, first payments and expenses to consecutive periods."""
    lo, hi = day_start(rows[0].start), day_start(rows[-1].end)

    def find(d: date) -> Period | None:
        return next((p for p in rows if p.start <= d < p.end), None)

    paid = db.execute(select(Payment.product_id, Payment.amount, Payment.discount_amount, Payment.paid_at).where(
        Payment.status.in_([PaymentStatus.paid, PaymentStatus.refunded]), Payment.paid_at >= lo, Payment.paid_at < hi)).all()
    for product_id, amount, discount, paid_at in paid:
        if p := find(local_day(paid_at)):
            p.gross += amount
            p.one_off += amount if product_id else 0
            p.discounts += discount
            p.transactions += 1
    for amount, paid_at in db.execute(select(InstitutionLicense.amount, InstitutionLicense.paid_at).where(
            InstitutionLicense.paid_at >= lo, InstitutionLicense.paid_at < hi)):
        if p := find(local_day(paid_at)):
            p.gross += amount
            p.institutions += amount
            p.transactions += 1
    for amount, refunded_at in db.execute(select(Payment.amount, Payment.refunded_at).where(
            Payment.status == PaymentStatus.refunded, Payment.refunded_at >= lo, Payment.refunded_at < hi)):
        if p := find(local_day(refunded_at)):
            p.refunds += amount
    for user_id, first in db.execute(select(Payment.user_id, func.min(Payment.paid_at)).where(
            Payment.paid_at.is_not(None)).group_by(Payment.user_id)):
        if first and lo <= aware(first) < hi and (p := find(local_day(first))):
            p.new_paying += 1
    for cat, amount, day in db.execute(select(Expense.category, Expense.amount, Expense.incurred_on).where(
            Expense.incurred_on >= rows[0].start, Expense.incurred_on < rows[-1].end)):
        if p := find(day):
            p.expenses[cat.value] += amount

    return rows


def report_csv(data: dict) -> str:
    cats = [c.value for c in ExpenseCategory]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Period", "From", "To", "Gross revenue", "Institution licences", "One-off sales", "Refunds", "Net revenue", "Discounts given", "Paid transactions",
                "New paying students", *[f"Expense: {c}" for c in cats], "Total expenses", "Profit", "Margin %"])
    for r in [*data["rows"], {**data["totals"], "label": "Total", "start": "", "end": ""}]:
        w.writerow([r["label"], r["start"], r["end"], r["gross_revenue"], r["institution_revenue"], r["one_off_revenue"], r["refunds"], r["net_revenue"], r["discounts"],
                    r["transactions"], r["new_paying_students"], *[r["expenses"][c] for c in cats], r["total_expenses"],
                    r["profit"], "" if r["margin"] is None else r["margin"]])
    return buf.getvalue()
