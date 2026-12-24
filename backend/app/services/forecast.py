"""Business & Revenue phase 4: monthly history, subscription analytics and revenue forecasting.

Financial data only (subscriptions, payments, licences, expenses); nothing here reads learning or MindCare data.
Months are Bangladesh calendar months.

Subscription movement (per paid payment, by the student's previous paid plan)
- new: first payment ever; reactivated: paid before, but had no paid plan just before this payment;
  renewal: same plan; upgrade / downgrade: a plan with a higher / lower monthly price.
- churned: paid access ended in the month and no other paid plan carried on from that moment.

Forecast (explainable, no black box)
- Student MRR next month = this month x (1 - monthly churn) + average net new MRR of the last three full months.
- Institution MRR follows the paid licences already signed (amount / term), so it drops when a licence ends.
- Revenue = projected student MRR + contracted licence payments due that month (a running licence still unpaid counts
  next month). Renewals of licences that end in the window are shown separately as upside, never in the base line.
- Expenses = the average of the last three full months, per category. Months before the first recorded expense don't count.
- The range widens with the month-to-month spread of net new MRR (25% either way while history is thin).
"""

import statistics
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from itertools import dropwhile

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InstitutionLicense, Payment, Subscription, SubscriptionPlan
from app.models.enums import BillingCycle, ExpenseCategory, PaymentStatus
from app.services.billing import aware
from app.services.revenue import DHAKA, Period, day_start, fill, local_day, pct

FORECAST_MONTHS = 6
HISTORY_MONTHS = 12


def month_start(d: date) -> date:
    return d.replace(day=1)


def add_month(d: date, k: int) -> date:
    m = d.month - 1 + k
    return date(d.year + m // 12, m % 12 + 1, 1)


def label(d: date) -> str:
    return d.strftime("%b %Y")


# ---------- book of subscriptions, loaded once ----------


@dataclass
class _Sub:
    id: uuid.UUID
    user_id: uuid.UUID
    plan_id: uuid.UUID
    start: datetime
    end: datetime  # when paid access ended or will end
    value: float  # monthly value from its latest payment


@dataclass
class Book:
    subs: list[_Sub]
    by_user: dict[uuid.UUID, list[_Sub]]
    payments: list[Payment]
    prices: dict[uuid.UUID, int]
    names: dict[uuid.UUID, str]
    licences: list[InstitutionLicense]
    now: datetime = field(default_factory=lambda: datetime.now(UTC))

    def active(self, user_id: uuid.UUID, t: datetime) -> _Sub | None:
        return next((s for s in self.by_user.get(user_id, []) if s.start <= t < s.end), None)

    def student_mrr(self, t: datetime) -> tuple[float, int]:
        live = [s for s in self.subs if s.start <= t < s.end]
        return sum(s.value for s in live), len({s.user_id for s in live})

    def institution_mrr(self, t: datetime) -> float:
        from app.services.institutions import monthly_value

        day = local_day(t)
        best: dict[uuid.UUID, InstitutionLicense] = {}
        for lic in self.licences:
            if not lic.paid_at or aware(lic.paid_at) > t or not (lic.starts_on <= day <= lic.ends_on):
                continue
            if lic.canceled_at and aware(lic.canceled_at) <= t:
                continue
            if lic.institution_id not in best or lic.starts_on > best[lic.institution_id].starts_on:
                best[lic.institution_id] = lic
        return sum(monthly_value(lic) for lic in best.values())


def load_book(db: Session) -> Book:
    rows = db.scalars(select(Subscription).where(Subscription.sponsored.is_(False))).all()
    # Plan payments only: one-off products (phase 5) aren't recurring, so they stay out of MRR movement and the forecast.
    payments = db.scalars(select(Payment).where(Payment.status.in_([PaymentStatus.paid, PaymentStatus.refunded]),
                                                Payment.paid_at.is_not(None), Payment.plan_id.is_not(None)).order_by(Payment.paid_at)).all()
    latest: dict[uuid.UUID, Payment] = {}
    for p in payments:
        if p.subscription_id:
            latest[p.subscription_id] = p
    subs = []
    for s in rows:
        p = latest.get(s.id)
        if not p:
            continue  # never paid for (e.g. created by a test checkout that failed)
        value = p.amount / 12 if p.billing_cycle == BillingCycle.yearly else float(p.amount)
        subs.append(_Sub(s.id, s.user_id, s.plan_id, aware(s.current_period_start), aware(s.ended_at or s.current_period_end), value))
    by_user: dict[uuid.UUID, list[_Sub]] = defaultdict(list)
    for s in subs:
        by_user[s.user_id].append(s)
    plans = db.scalars(select(SubscriptionPlan)).all()
    licences = db.scalars(select(InstitutionLicense)).all()
    return Book(subs, by_user, list(payments), {p.id: p.price_monthly for p in plans}, {p.id: p.name for p in plans}, list(licences))


def _month_value(p: Payment) -> float:
    return p.amount / 12 if p.billing_cycle == BillingCycle.yearly else float(p.amount)


# ---------- subscription analytics ----------


def movement(book: Book, months: list[date]) -> list[dict]:
    """Per month: subscriber movement and MRR movement."""
    rows = {m: {"month": m.isoformat()[:7], "label": label(m), "new": 0, "reactivated": 0, "renewals": 0, "upgrades": 0,
                "downgrades": 0, "churned": 0, "new_mrr": 0.0, "expansion_mrr": 0.0, "contraction_mrr": 0.0, "churned_mrr": 0.0}
            for m in months}

    def bucket(t: datetime) -> dict | None:
        return rows.get(month_start(local_day(t)))

    seen: dict[uuid.UUID, Payment] = {}
    for p in book.payments:
        prev = seen.get(p.user_id)
        seen[p.user_id] = p
        r = bucket(p.paid_at)
        if r is None:
            continue
        value = _month_value(p)
        before = book.active(p.user_id, aware(p.paid_at) - timedelta(seconds=1))
        if prev is None:
            r["new"] += 1
            r["new_mrr"] += value
        elif before is None:
            r["reactivated"] += 1
            r["new_mrr"] += value
        elif p.plan_id == before.plan_id:
            r["renewals"] += 1
        elif book.prices.get(p.plan_id, 0) > book.prices.get(before.plan_id, 0):
            r["upgrades"] += 1
            r["expansion_mrr"] += max(0.0, value - before.value)
        else:
            r["downgrades"] += 1
            r["contraction_mrr"] += max(0.0, before.value - value)

    for s in book.subs:
        if s.end > book.now:
            continue
        r = bucket(s.end)
        if r is None or book.active(s.user_id, s.end + timedelta(seconds=1)):
            continue
        r["churned"] += 1
        r["churned_mrr"] += s.value

    out = []
    for m in months:
        r = rows[m]
        end = min(day_start(add_month(m, 1)), book.now)
        start_mrr, start_subs = book.student_mrr(day_start(m) - timedelta(seconds=1))
        mrr, subs = book.student_mrr(end)
        net_new = r["new_mrr"] + r["expansion_mrr"] - r["contraction_mrr"] - r["churned_mrr"]
        out.append({**{k: round(v) if isinstance(v, float) else v for k, v in r.items()},
                    "net_new_mrr": round(net_new), "paying_start": start_subs, "paying_end": subs,
                    "student_mrr": round(mrr), "institution_mrr": round(book.institution_mrr(end)),
                    "churn_rate": pct(r["churned"], start_subs + r["new"] + r["reactivated"]) or 0.0,
                    "partial": end == book.now})
    return out


def cohorts(book: Book, today: date, count: int = 6) -> list[dict]:
    """Students by the month of their first payment; the share still paying at the end of each later month."""
    first: dict[uuid.UUID, date] = {}
    for p in book.payments:
        first.setdefault(p.user_id, month_start(local_day(p.paid_at)))
    current = month_start(today)
    out = []
    for k in range(count - 1, -1, -1):
        m = add_month(current, -k)
        members = [u for u, f in first.items() if f == m]
        cells = []
        for j in range(0, k + 1):
            t = min(day_start(add_month(m, j + 1)) - timedelta(seconds=1), book.now)
            still = sum(1 for u in members if book.active(u, t))
            cells.append(pct(still, len(members)))
        out.append({"month": m.isoformat()[:7], "label": label(m), "students": len(members), "retention": cells})
    return out


def mix(db: Session, book: Book) -> dict:
    live = [s for s in book.subs if s.start <= book.now < s.end]
    plans: dict[str, dict] = defaultdict(lambda: {"subscribers": 0, "mrr": 0.0})
    for s in live:
        plans[book.names.get(s.plan_id, "Plan")]["subscribers"] += 1
        plans[book.names.get(s.plan_id, "Plan")]["mrr"] += s.value
    cycles = {"monthly": 0, "yearly": 0}
    latest: dict[uuid.UUID, Payment] = {}
    for p in book.payments:
        if p.subscription_id:
            latest[p.subscription_id] = p
    for s in live:
        if p := latest.get(s.id):
            cycles[p.billing_cycle.value] += 1
    window = book.now - timedelta(days=90)
    recent = [p for p in book.payments if aware(p.paid_at) >= window]
    with_coupon = [p for p in recent if p.coupon_id]
    return {
        "plans": [{"plan": k, "subscribers": v["subscribers"], "mrr": round(v["mrr"])} for k, v in sorted(plans.items(), key=lambda x: -x[1]["mrr"])],
        "cycles": cycles,
        "coupon_share_90d": pct(len(with_coupon), len(recent)),
        "avg_discount_90d": round(sum(p.discount_amount for p in with_coupon) / len(with_coupon)) if with_coupon else None,
    }


def subscription_analytics(db: Session) -> dict:
    book = load_book(db)
    today = local_day(book.now)
    months = [add_month(month_start(today), -k) for k in range(HISTORY_MONTHS - 1, -1, -1)]
    return {"months": movement(book, months), "cohorts": cohorts(book, today), "mix": mix(db, book), "currency": "BDT"}


# ---------- forecast ----------


def history(db: Session, book: Book, months: list[date]) -> list[dict]:
    rows = fill(db, [Period(label(m), m, add_month(m, 1)) for m in months])
    out = []
    for m, p in zip(months, rows, strict=True):
        end = min(day_start(add_month(m, 1)), book.now)
        r = p.row()
        out.append({"month": m.isoformat()[:7], "label": r["label"], "revenue": r["net_revenue"], "expenses": r["total_expenses"],
                    "profit": r["profit"], "expenses_by_category": r["expenses"], "institution_revenue": r["institution_revenue"],
                    "student_mrr": round(book.student_mrr(end)[0]), "institution_mrr": round(book.institution_mrr(end)),
                    "paying": book.student_mrr(end)[1], "partial": end == book.now})
    return out


def forecast(db: Session) -> dict:
    book = load_book(db)
    today = local_day(book.now)
    this = month_start(today)
    past = [add_month(this, -k) for k in range(HISTORY_MONTHS - 1, -1, -1)]  # includes this (partial) month
    hist = history(db, book, past)
    moves = movement(book, past)
    full = [m for m in moves if not m["partial"]]
    used = [m for m in full if m["paying_start"] or m["new"] or m["reactivated"]][-3:]
    data_months = len([m for m in full if m["paying_start"] or m["new"] or m["reactivated"] or m["churned"]])

    churn = statistics.mean(m["churn_rate"] for m in used) / 100 if used else 0.0
    churn = min(max(churn, 0.0), 0.5)
    net_new = statistics.mean(m["new_mrr"] + m["expansion_mrr"] - m["contraction_mrr"] for m in used) if used else 0.0
    new_subs = statistics.mean(m["new"] + m["reactivated"] for m in used) if used else 0.0
    spread = statistics.pstdev([m["net_new_mrr"] for m in used]) if len(used) >= 2 else None

    exp_months = list(dropwhile(lambda h: not h["expenses"], (h for h in hist if not h["partial"])))[-3:]
    exp_avg = {c.value: (statistics.mean(h["expenses_by_category"][c.value] for h in exp_months) if exp_months else 0.0)
               for c in ExpenseCategory}

    student_mrr, paying = book.student_mrr(book.now)
    rows = []
    for k in range(1, FORECAST_MONTHS + 1):
        m = add_month(this, k)
        student_mrr = student_mrr * (1 - churn) + net_new
        paying = paying * (1 - churn) + new_subs
        inst_mrr = _future_institution_mrr(book, m)
        contracted = sum(lic.amount for lic in book.licences
                         if not lic.paid_at and not lic.canceled_at and lic.ends_on >= today
                         and max(month_start(lic.starts_on), add_month(this, 1)) == m)
        upside = sum(lic.amount for lic in book.licences
                     if lic.paid_at and not lic.canceled_at and month_start(lic.ends_on + timedelta(days=1)) == m
                     and not any(o.renewed_from_id == lic.id and not o.canceled_at for o in book.licences))
        revenue = student_mrr + contracted
        band = (spread * k ** 0.5) if spread is not None else 0.25 * revenue
        expenses = sum(exp_avg.values())
        rows.append({
            "month": m.isoformat()[:7], "label": label(m), "student_mrr": round(student_mrr), "institution_mrr": round(inst_mrr),
            "mrr": round(student_mrr + inst_mrr), "paying": round(paying), "revenue": round(revenue),
            "revenue_low": max(0, round(revenue - band)), "revenue_high": round(revenue + band),
            "contracted_licences": contracted, "renewal_upside": upside,
            "expenses": round(expenses), "profit": round(revenue - expenses),
        })

    confidence = "low" if data_months < 3 else "medium" if data_months < 6 else "high"
    return {
        "currency": "BDT", "history": hist, "forecast": rows, "confidence": confidence, "data_months": data_months,
        "assumptions": {
            "monthly_churn": round(churn * 100, 1), "net_new_mrr_per_month": round(net_new), "new_subscribers_per_month": round(new_subs, 1),
            "expenses_per_month": round(sum(exp_avg.values())), "based_on_months": [m["label"] for m in used],
        },
        "totals": {
            "revenue": sum(r["revenue"] for r in rows), "expenses": sum(r["expenses"] for r in rows),
            "profit": sum(r["profit"] for r in rows), "renewal_upside": sum(r["renewal_upside"] for r in rows),
            "mrr_change": (rows[-1]["mrr"] - round(book.student_mrr(book.now)[0] + book.institution_mrr(book.now))) if rows else 0,
        },
    }


def _future_institution_mrr(book: Book, m: date) -> float:
    """Institution MRR in a future month from licences already paid (they run to their end date)."""
    from app.services.institutions import monthly_value

    day = m + timedelta(days=14)
    best: dict[uuid.UUID, InstitutionLicense] = {}
    for lic in book.licences:
        if not lic.paid_at or lic.canceled_at or not (lic.starts_on <= day <= lic.ends_on):
            continue
        if lic.institution_id not in best or lic.starts_on > best[lic.institution_id].starts_on:
            best[lic.institution_id] = lic
    return sum(monthly_value(lic) for lic in best.values())


def month_bounds(m: date) -> tuple[datetime, datetime]:
    return datetime(m.year, m.month, 1, tzinfo=DHAKA), day_start(add_month(m, 1))
