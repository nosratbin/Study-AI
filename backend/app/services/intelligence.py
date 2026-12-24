"""Business & Revenue phase 4: AI usage cost analysis, business insights and performance reports.

Privacy: AI usage is counted (messages and tokens per student and plan), never read. No message content, names or
emails reach these results or the model. The AI-written summary is given aggregate numbers only.
"""

import json
import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import AIConversation, AIMessage, BusinessInsight, Expense, InstitutionLicense, Partner, Role, User
from app.models.enums import ChatRole, ExpenseCategory, PartnerStatus
from app.services import billing, forecast, revenue
from app.services.billing import aware
from app.services.revenue import Period, day_start, fill, local_day, pct

# ---------- AI usage & cost ----------


def ai_costs(db: Session, days: int = 30, rate_per_million: float | None = None) -> dict:
    """AI Tutor usage by students over `days`, what it cost, and how it compares with what each plan earns.

    Actual cost comes from AI API expenses recorded in the window. `rate_per_million` (BDT per million tokens) gives
    an estimate when nothing is recorded yet, e.g. once free provider quotas run out.
    """
    now = datetime.now(UTC)
    since = now - timedelta(days=days)
    rows = db.execute(
        select(AIConversation.user_id, AIMessage.role, AIMessage.tokens, AIMessage.created_at)
        .join(AIConversation, AIConversation.id == AIMessage.conversation_id)
        .join(User, User.id == AIConversation.user_id)
        .where(AIMessage.created_at >= since, User.role == Role.student, User.is_guest.is_(False))
    ).all()

    first = local_day(since)
    series = {(first + timedelta(days=i)).isoformat(): {"messages": 0, "tokens": 0} for i in range((local_day(now) - first).days + 1)}
    per_user: dict[uuid.UUID, dict] = defaultdict(lambda: {"messages": 0, "tokens": 0, "days": defaultdict(int)})
    for uid, role, tokens, at in rows:
        day = local_day(at).isoformat()
        if role == ChatRole.user:
            per_user[uid]["days"][day] += 1  # questions asked: what the daily limit counts
            continue
        per_user[uid]["messages"] += 1
        per_user[uid]["tokens"] += tokens or 0
        if day in series:
            series[day]["messages"] += 1
            series[day]["tokens"] += tokens or 0

    user_plans = billing.effective_plans(db, list(per_user))
    plans: dict[str, dict] = defaultdict(lambda: {"students": 0, "messages": 0, "tokens": 0, "price_monthly": 0,
                                                  "limit": None, "limit_days": 0, "students_at_limit": 0})
    for uid, u in per_user.items():
        plan = user_plans[uid]
        name = plan.name if plan else "Free"
        limit = billing.plan_daily_limit(plan)
        p = plans[name]
        p["students"] += 1
        p["messages"] += u["messages"]
        p["tokens"] += u["tokens"]
        p["price_monthly"] = plan.price_monthly if plan else 0
        p["limit"] = limit
        hits = sum(1 for n in u["days"].values() if n >= limit)
        p["limit_days"] += hits
        p["students_at_limit"] += 1 if hits else 0

    messages = sum(u["messages"] for u in per_user.values())
    tokens = sum(u["tokens"] for u in per_user.values())
    actual = int(db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.category == ExpenseCategory.ai_api, Expense.incurred_on >= first)) or 0)
    if actual:
        per_token, source = actual / tokens if tokens else None, "expenses"
    elif rate_per_million:
        per_token, source = rate_per_million / 1_000_000, "estimate"
    else:
        per_token, source = None, "none"
    cost = actual if source == "expenses" else round(tokens * per_token, 2) if source == "estimate" else None
    students = db.scalar(select(func.count()).select_from(User).where(User.role == Role.student, User.is_guest.is_(False))) or 0
    rev = revenue.kpis(db)["revenue_30d"] if days == 30 else _revenue(db, since, now)
    scale = 30 / days  # per-student monthly figures, whatever the window

    plan_rows = []
    for name, p in sorted(plans.items(), key=lambda x: -x[1]["tokens"]):
        c = p["tokens"] * per_token if per_token is not None else None
        monthly_cost = c / p["students"] * scale if c is not None and p["students"] else None
        plan_rows.append({
            "plan": name, "students": p["students"], "messages": p["messages"], "tokens": p["tokens"],
            "share": pct(p["tokens"], tokens), "messages_per_student": round(p["messages"] / p["students"], 1) if p["students"] else 0,
            "cost": round(c, 2) if c is not None else None,
            "cost_per_student_month": round(monthly_cost, 2) if monthly_cost is not None else None,
            "price_monthly": p["price_monthly"],
            "cost_share_of_price": pct(monthly_cost, p["price_monthly"]) if monthly_cost is not None and p["price_monthly"] else None,
            "daily_limit": p["limit"], "students_at_limit": p["students_at_limit"], "limit_days": p["limit_days"],
        })

    return {
        "currency": "BDT", "days": days, "cost_source": source, "rate_per_million": rate_per_million,
        "messages": messages, "tokens": tokens, "active_students": len(per_user), "students": students,
        "tokens_per_message": round(tokens / messages) if messages else None,
        "messages_per_active_student": round(messages / len(per_user), 1) if per_user else None,
        "ai_expenses": actual, "cost": cost,
        "cost_per_million_tokens": round(per_token * 1_000_000, 2) if per_token is not None else None,
        "cost_per_message": round(cost / messages, 3) if cost is not None and messages else None,
        "cost_per_active_student": round(cost / len(per_user), 2) if cost is not None and per_user else None,
        "cost_per_student": round(cost / students, 2) if cost is not None and students else None,
        "revenue": rev, "cost_share_of_revenue": pct(cost, rev) if cost is not None and rev else None,
        "plans": plan_rows,
        "daily": [{"day": d, **v} for d, v in series.items()],
    }


def _revenue(db: Session, since: datetime, until: datetime) -> int:
    start, end = local_day(since), local_day(until) + timedelta(days=1)
    return fill(db, [Period("window", start, end)])[0].row()["net_revenue"]


# ---------- rule-based insights (always available, no AI) ----------


def rule_insights(k: dict, fc: dict, ai: dict, subs: dict) -> list[dict]:
    out: list[dict] = []

    def add(key: str, tone: str, title: str, detail: str) -> None:
        out.append({"key": key, "tone": tone, "title": title, "detail": detail})

    money = lambda n: f"{'−' if round(n) < 0 else ''}৳{abs(round(n)):,}"  # noqa: E731
    if fc["data_months"] < 3:
        add("thin_data", "info", "Forecasts are rough for now",
            f"Only {fc['data_months']} full month{'s' if fc['data_months'] != 1 else ''} of paid activity so far. Trends settle after about three months.")
    if k["paying_subscribers"] == 0 and k["institutions_active"] == 0:
        add("no_paying", "watch", "No paying customers yet", "No student plan or institution licence is bringing in money right now.")
    if k["churn_rate_30d"] >= 10:
        add("churn", "risk", f"Churn is high at {k['churn_rate_30d']}%",
            "Paying students are leaving faster than one in ten a month. Check why on renewals and cancellations.")
    if k["students"] >= 50 and (k["conversion_rate"] or 0) < 2:
        add("conversion", "watch", f"Only {k['conversion_rate'] or 0}% of students have ever paid",
            f"Out of {k['students']:,} students. Try a coupon campaign or show Plus where students meet the Free limit.")
    if k["gross_profit_30d"] < 0:
        add("loss", "risk", f"Spending more than earning: {money(k['gross_profit_30d'])} in 30 days",
            f"Revenue {money(k['revenue_30d'])} against expenses {money(k['expenses_30d'])}.")
    if k["licenses_unpaid"]:
        add("unpaid", "watch", f"{k['licenses_unpaid']} running licence{'s' if k['licenses_unpaid'] != 1 else ''} not paid yet",
            "Students already have the plan. Follow up on the invoice.")
    if k["licenses_expiring_30d"]:
        add("expiring", "watch", f"{k['licenses_expiring_30d']} licence{'s' if k['licenses_expiring_30d'] != 1 else ''} end within 30 days",
            "Renew them so students keep their plan without a gap.")
    change = fc["totals"]["mrr_change"]
    if fc["data_months"] >= 3 and change < 0:
        add("mrr_down", "risk", f"MRR is on course to fall by {money(-change)} in six months",
            f"At {fc['assumptions']['monthly_churn']}% monthly churn and {money(fc['assumptions']['net_new_mrr_per_month'])} new MRR a month.")
    elif fc["data_months"] >= 3 and change > 0:
        add("mrr_up", "positive", f"MRR is on course to grow by {money(change)} in six months",
            f"If the last {len(fc['assumptions']['based_on_months'])} months' pace holds.")
    if fc["totals"]["renewal_upside"]:
        add("renewals", "positive", f"{money(fc['totals']['renewal_upside'])} of licence renewals come up in six months",
            "Not in the forecast until signed.")
    free = next((p for p in ai["plans"] if p["price_monthly"] == 0), None)
    if free and free["students_at_limit"]:
        add("upsell", "positive", f"{free['students_at_limit']} Free student{'s' if free['students_at_limit'] != 1 else ''} hit the AI Tutor limit",
            f"On {free['limit_days']} day{'s' if free['limit_days'] != 1 else ''} in the last {ai['days']} days. They are the likeliest to upgrade.")
    if ai["tokens"] and ai["cost_source"] == "none":
        add("ai_cost_unknown", "info", "AI cost isn't tracked yet",
            f"Students used {ai['tokens']:,} tokens in {ai['days']} days. Record AI API bills as expenses, or set an estimated rate, to see the cost.")
    share = ai["cost_share_of_revenue"]
    if share is not None and share >= 30:
        add("ai_cost_high", "risk", f"AI costs take {share}% of revenue", "Consider tighter Free limits or cheaper models for simple questions.")
    for p in ai["plans"]:
        if p["cost_share_of_price"] is not None and p["cost_share_of_price"] >= 50:
            add(f"plan_margin_{p['plan']}", "risk", f"{p['plan']} students cost {p['cost_share_of_price']}% of the price in AI",
                f"About {money(p['cost_per_student_month'])} a month each against {money(p['price_monthly'])}.")
    if (subs["mix"]["coupon_share_90d"] or 0) >= 50:
        add("coupons", "watch", f"{subs['mix']['coupon_share_90d']}% of payments used a coupon",
            "Heavy discounting can train students to wait for offers.")
    order = {"risk": 0, "watch": 1, "positive": 2, "info": 3}
    return sorted(out, key=lambda x: order[x["tone"]])


# ---------- snapshot & AI-written summary ----------


def snapshot(db: Session) -> dict:
    """Everything the insights need, aggregated. Safe to show a model: no personal data."""
    k = revenue.kpis(db)
    fc = forecast.forecast(db)
    subs = forecast.subscription_analytics(db)
    ai = ai_costs(db, 30)
    rules = rule_insights(k, fc, ai, subs)
    recent = [m for m in subs["months"] if not m["partial"]][-3:]
    return {
        "as_of": local_day(datetime.now(UTC)).isoformat(), "currency": "BDT",
        "kpis": k,
        "last_3_months": [{x: m[x] for x in ("label", "new", "reactivated", "upgrades", "downgrades", "churned", "net_new_mrr", "student_mrr",
                                              "institution_mrr", "paying_end")} for m in recent],
        "plan_mix": subs["mix"],
        "forecast": {"confidence": fc["confidence"], "data_months": fc["data_months"], "assumptions": fc["assumptions"],
                     "totals": fc["totals"], "months": [{x: r[x] for x in ("label", "mrr", "revenue", "revenue_low", "revenue_high", "expenses", "profit")}
                                                        for r in fc["forecast"]]},
        "ai_usage_30d": {x: ai[x] for x in ("messages", "tokens", "active_students", "cost_source", "cost", "cost_per_student", "cost_share_of_revenue")}
                        | {"plans": [{x: p[x] for x in ("plan", "students", "tokens", "cost_per_student_month", "price_monthly", "students_at_limit")} for p in ai["plans"]]},
        "rule_findings": [{x: r[x] for x in ("tone", "title")} for r in rules],
    }, rules


INSIGHT_SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string"},
        "insights": {"type": "array", "items": {"type": "object", "properties": {
            "title": {"type": "string"}, "detail": {"type": "string"}, "tone": {"type": "string", "enum": ["positive", "watch", "risk"]}},
            "required": ["title", "detail", "tone"]}},
        "actions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["headline", "insights", "actions"],
}

SYSTEM = """You are the finance analyst for IccheGhuri, an AI learning platform for Bangladeshi students (school, college and
university). Plans: Free, Student Plus and Student Pro (monthly or yearly), plus institution licences sold to schools.
Amounts are Bangladeshi taka (BDT, written ৳). Payments may be test payments while the business is young.

Write a short business review from the JSON data the user sends.
- Use only numbers that appear in the data. Never invent figures, customers, market data or causes you can't see.
- If the data is thin (few months, zero values), say so plainly and keep conclusions modest.
- "headline": one sentence, at most 25 words.
- "insights": 3 to 6 items. "title" at most 12 words; "detail" one or two sentences; "tone" is positive, watch or risk.
- "actions": 2 to 4 concrete next steps an admin can take in the product this month (pricing, coupons, licences,
  renewals, AI limits, expenses). Keep each under 25 words.
- Plain, friendly English. No jargon without explanation. Keep education affordable: never suggest raising Free limits away entirely."""


def generate_insight(db: Session, admin: User, llm) -> BusinessInsight:
    from app.services.llm import ChatTurn, parse_json

    snap, _ = snapshot(db)
    db.commit()  # give the database connection back while the model answers
    result = llm.generate(SYSTEM, [ChatTurn(role="user", content=json.dumps(snap, default=str))], json_schema=INSIGHT_SCHEMA,
                          temperature=0.2, max_tokens=1500)
    if result.blocked or not result.text:
        raise ApiError(502, "insight_failed", "The AI model didn't return a summary. Try again in a minute.")
    try:
        data = parse_json(result.text)
    except Exception:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("insights"), list):
        raise ApiError(502, "insight_failed", "The AI model returned something unreadable. Try again in a minute.")
    tones = {"positive", "watch", "risk"}
    insights = [{"title": str(i.get("title", ""))[:200], "detail": str(i.get("detail", ""))[:600],
                 "tone": i.get("tone") if i.get("tone") in tones else "watch"}
                for i in data["insights"] if isinstance(i, dict) and i.get("title")][:6]
    actions = [str(a)[:300] for a in (data.get("actions") or []) if isinstance(a, str) and a.strip()][:4]
    row = BusinessInsight(created_by=admin.id, provider=str(result.extra.get("model") or getattr(llm, "name", "")),
                          headline=str(data.get("headline") or "Business review")[:300],
                          content={"insights": insights, "actions": actions}, snapshot=snap)
    db.add(row)
    db.commit()
    return row


# ---------- performance report ----------


def parse_period(raw: str) -> tuple[str, date, date, date, date]:
    """'2026-11' (a month) or '2026-Q4' (a quarter) -> (label, start, end, previous start, previous end)."""
    try:
        if "-Q" in raw.upper():
            y, q = raw.upper().split("-Q")
            year, quarter = int(y), int(q)
            if not 1 <= quarter <= 4:
                raise ValueError
            start = date(year, 3 * quarter - 2, 1)
            end, prev = forecast.add_month(start, 3), forecast.add_month(start, -3)
            return f"Q{quarter} {year}", start, end, prev, start
        y, m = raw.split("-")
        start = date(int(y), int(m), 1)
        return start.strftime("%B %Y"), start, forecast.add_month(start, 1), forecast.add_month(start, -1), start
    except (ValueError, TypeError):
        raise ApiError(422, "invalid_period", "Use a month like 2026-11 or a quarter like 2026-Q4.",
                       details=[{"field": "period", "message": "Use 2026-11 or 2026-Q4"}])


def _change(now: float, before: float) -> float | None:
    return round(100 * (now - before) / abs(before), 1) if before else None


def performance(db: Session, raw: str) -> dict:
    name, start, end, prev_start, prev_end = parse_period(raw)
    today = local_day(datetime.now(UTC))
    if start > today:
        raise ApiError(422, "future_period", "That period hasn't started yet.")
    cur, prev = (p.row() for p in fill(db, [Period(name, start, end)]) + fill(db, [Period("previous", prev_start, prev_end)]))
    book = forecast.load_book(db)
    months = [forecast.add_month(start, i) for i in range((end.year - start.year) * 12 + end.month - start.month)]
    moves = forecast.movement(book, months)
    t_end = min(day_start(end), book.now)
    t_prev = day_start(start) - timedelta(seconds=1)
    mrr_end = book.student_mrr(t_end)[0] + book.institution_mrr(t_end)
    mrr_start = book.student_mrr(t_prev)[0] + book.institution_mrr(t_prev)
    s_start, s_end = day_start(start), day_start(end)

    ai_rows = db.execute(select(func.count(), func.coalesce(func.sum(AIMessage.tokens), 0))
                         .select_from(AIMessage).join(AIConversation, AIConversation.id == AIMessage.conversation_id)
                         .join(User, User.id == AIConversation.user_id)
                         .where(AIMessage.role == ChatRole.assistant, AIMessage.created_at >= s_start, AIMessage.created_at < s_end,
                                User.role == Role.student, User.is_guest.is_(False))).one()
    ai_users = db.scalar(select(func.count(func.distinct(AIConversation.user_id))).select_from(AIMessage)
                         .join(AIConversation, AIConversation.id == AIMessage.conversation_id).join(User, User.id == AIConversation.user_id)
                         .where(AIMessage.created_at >= s_start, AIMessage.created_at < s_end, User.role == Role.student,
                                User.is_guest.is_(False))) or 0
    new_students = db.scalar(select(func.count()).select_from(User).where(
        User.role == Role.student, User.is_guest.is_(False), User.created_at >= s_start, User.created_at < s_end)) or 0
    lic_paid = db.execute(select(func.count(), func.coalesce(func.sum(InstitutionLicense.amount), 0)).where(
        InstitutionLicense.paid_at >= s_start, InstitutionLicense.paid_at < s_end)).one()
    ai_spend = cur["expenses"][ExpenseCategory.ai_api.value]
    latest = db.scalar(select(BusinessInsight).order_by(BusinessInsight.created_at.desc()))

    return {
        "period": raw, "label": name, "start": start.isoformat(), "end": (end - timedelta(days=1)).isoformat(),
        "complete": end <= today, "currency": "BDT", "generated_at": datetime.now(UTC),
        "pnl": cur, "previous": prev,
        "changes": {k: _change(cur[k], prev[k]) for k in ("net_revenue", "total_expenses", "profit", "transactions", "new_paying_students")},
        "mrr": {"start": round(mrr_start), "end": round(mrr_end), "change": _change(mrr_end, mrr_start)},
        "subscriptions": {k: sum(m[k] for m in moves) for k in ("new", "reactivated", "renewals", "upgrades", "downgrades", "churned",
                                                                 "new_mrr", "expansion_mrr", "contraction_mrr", "churned_mrr")}
                         | {"paying_start": moves[0]["paying_start"], "paying_end": moves[-1]["paying_end"]},
        "students": {"new": new_students},
        "ai": {"messages": ai_rows[0], "tokens": int(ai_rows[1]), "active_students": ai_users, "spend": ai_spend,
               "cost_per_message": round(ai_spend / ai_rows[0], 3) if ai_spend and ai_rows[0] else None},
        "institutions": {"licences_paid": lic_paid[0], "licence_revenue": int(lic_paid[1]),
                         "partners_active": db.scalar(select(func.count()).select_from(Partner).where(Partner.status == PartnerStatus.active)) or 0},
        "insight": {"headline": latest.headline, "created_at": aware(latest.created_at)} if latest else None,
    }
