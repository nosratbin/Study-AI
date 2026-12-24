"""Business & Revenue phase 4: subscription analytics, forecasting, AI cost analysis, insights and performance reports."""

import inspect
import json
from datetime import UTC, date, datetime, timedelta

import pytest

from app.main import app
from app.models import AIConversation, AIMessage, Expense, Institution, InstitutionLicense, InstitutionMember, Payment, Role, Subscription, User
from app.models.enums import (
    BillingCycle,
    ChatRole,
    ExpenseCategory,
    InstitutionKind,
    InstitutionStatus,
    MemberRole,
    PaymentProvider,
    PaymentStatus,
    SubscriptionStatus,
)
from app.seed_plans import seed_plans
from app.services import billing, forecast, intelligence
from app.services.llm import get_llm
from app.services.revenue import DHAKA

from .fakes import FakeLLM
from .test_phase4 import staff, student


@pytest.fixture()
def plans(db_session):
    seed_plans(db_session)


def month(k: int) -> datetime:
    """Noon on the 5th, k months from this month (Bangladesh time)."""
    d = forecast.add_month(datetime.now(DHAKA).date().replace(day=1), k)
    return datetime(d.year, d.month, 5, 12, tzinfo=DHAKA)


def make_student(db, email: str) -> User:
    u = User(email=email, full_name=email.split("@")[0].title(), role=Role.student, email_verified_at=datetime.now(UTC))
    db.add(u)
    db.commit()
    return u


def paid(db, user: User, slug: str, start: datetime, months: int = 1, ended_at: datetime | None = None, cycle=BillingCycle.monthly) -> Subscription:
    plan = billing.plan_by_slug(db, slug)
    end = billing.add_months(start, months)
    status = SubscriptionStatus.active if end > datetime.now(UTC) and not ended_at else SubscriptionStatus.expired
    sub = Subscription(user_id=user.id, plan_id=plan.id, billing_cycle=cycle, status=status, current_period_start=start,
                       current_period_end=end, ended_at=ended_at)
    db.add(sub)
    db.flush()
    amount = plan.price_yearly if cycle == BillingCycle.yearly else plan.price_monthly
    db.add(Payment(user_id=user.id, plan_id=plan.id, subscription_id=sub.id, billing_cycle=cycle, amount=amount, list_amount=amount,
                   currency="BDT", provider=PaymentProvider.test, status=PaymentStatus.paid, tran_id=f"T{user.id.hex[:8]}{start:%m%d%H}{slug}",
                   paid_at=start, details={}))
    db.commit()
    return sub


def history(db):
    """Three students over the last four months: renewals, an upgrade, a churn, a reactivation."""
    a, b, c = (make_student(db, f"{n}@example.com") for n in ("asha", "bilal", "chandni"))
    s1 = paid(db, a, "plus", month(-3))
    s1.ended_at = month(-2)
    s1.status = SubscriptionStatus.canceled
    s2 = paid(db, a, "plus", month(-2))  # renewal (in practice the same sub extends; separate rows are equivalent here)
    s2.ended_at = month(-1)
    s2.status = SubscriptionStatus.canceled
    paid(db, a, "pro", month(-1), months=3)  # upgrade, still active
    paid(db, b, "plus", month(-3))  # ends month(-2) with nothing after: churn
    paid(db, c, "plus", month(-3), months=1)
    paid(db, c, "plus", month(-1), months=2)  # comes back after a gap: reactivation
    db.commit()
    return a, b, c


# ---------- subscription analytics ----------


def test_movement_classifies_payments_and_churn(client, db_session, plans):
    history(db_session)
    admin = staff(db_session)
    r = client.get("/api/admin/revenue/subscriptions", headers=admin)
    assert r.status_code == 200, r.text
    months = {m["month"]: m for m in r.json()["months"]}
    key = lambda k: month(k).strftime("%Y-%m")  # noqa: E731
    m3, m2, m1 = months[key(-3)], months[key(-2)], months[key(-1)]
    assert (m3["new"], m3["churned"]) == (3, 0) and m3["new_mrr"] == 3 * 199
    assert (m2["renewals"], m2["churned"]) == (1, 2)  # asha renews; bilal and chandni lapse
    assert (m1["upgrades"], m1["reactivated"]) == (1, 1) and m1["expansion_mrr"] == 399 - 199
    assert m1["paying_end"] == 2 and m1["student_mrr"] == 399 + 199
    assert len(r.json()["months"]) == 12 and r.json()["months"][-1]["partial"] is True

    cohort = next(c for c in r.json()["cohorts"] if c["month"] == key(-3))
    assert cohort["students"] == 3 and cohort["retention"][0] == 100.0 and cohort["retention"][1] == pytest.approx(33.3)
    mix = r.json()["mix"]
    assert {p["plan"] for p in mix["plans"]} == {"Student Pro", "Student Plus"} and mix["cycles"]["monthly"] == 2


# ---------- forecast ----------


def test_forecast_projects_from_churn_and_new_mrr(client, db_session, plans):
    history(db_session)
    admin = staff(db_session)
    for k in (-3, -2, -1):
        db_session.add(Expense(category=ExpenseCategory.hosting, description="Server", amount=300, incurred_on=month(k).date()))
    inst = Institution(name="Forecast School")
    db_session.add(inst)
    db_session.flush()
    plan = billing.plan_by_slug(db_session, "pro")
    nxt = forecast.add_month(month(0).date().replace(day=1), 1)
    db_session.add(InstitutionLicense(institution_id=inst.id, plan_id=plan.id, seats=10, amount=6000, starts_on=nxt + timedelta(days=2),
                                      ends_on=nxt + timedelta(days=200)))  # signed, unpaid: contracted revenue next month
    db_session.commit()

    f = client.get("/api/admin/revenue/forecast", headers=admin).json()
    assert f["data_months"] >= 3 and f["confidence"] == "medium" and len(f["forecast"]) == 6
    a = f["assumptions"]
    assert a["expenses_per_month"] == 300 and len(a["based_on_months"]) == 3 and a["monthly_churn"] > 0
    first = f["forecast"][0]
    assert first["contracted_licences"] == 6000 and first["revenue"] >= 6000
    assert all(r["revenue_low"] <= r["revenue"] <= r["revenue_high"] for r in f["forecast"])
    assert all(r["expenses"] == 300 and r["profit"] == r["revenue"] - 300 for r in f["forecast"])
    assert len(f["history"]) == 12 and f["history"][-2]["expenses"] in (0, 300)


def test_forecast_expenses_skip_months_before_the_first_record(client, db_session, plans):
    admin = staff(db_session)
    first = Expense(category=ExpenseCategory.hosting, description="Server", amount=300, incurred_on=month(-2).date())
    db_session.add(first)
    db_session.commit()

    def monthly():
        return client.get("/api/admin/revenue/forecast", headers=admin).json()["assumptions"]["expenses_per_month"]

    assert monthly() == 150  # month -3 had no records yet; month -1 really cost nothing
    first.incurred_on = month(-1).date()
    db_session.commit()
    assert monthly() == 300


def test_forecast_with_no_history_is_flat_and_low_confidence(client, db_session, plans):
    admin = staff(db_session)
    f = client.get("/api/admin/revenue/forecast", headers=admin).json()
    assert f["confidence"] == "low" and f["data_months"] == 0
    assert all(r["revenue"] == 0 and r["mrr"] == 0 for r in f["forecast"])


def test_forecast_counts_a_running_unpaid_licence_once_next_month(client, db_session, plans):
    admin = staff(db_session)
    today = datetime.now(DHAKA).date()
    plan = billing.plan_by_slug(db_session, "pro")
    inst = Institution(name="Late Payer School")
    db_session.add(inst)
    db_session.flush()
    for amount, start, end in ((6000, -40, 200), (999, -90, -1)):  # still running; ended without ever being paid
        db_session.add(InstitutionLicense(institution_id=inst.id, plan_id=plan.id, seats=10, amount=amount,
                                          starts_on=today + timedelta(days=start), ends_on=today + timedelta(days=end)))
    db_session.commit()
    f = client.get("/api/admin/revenue/forecast", headers=admin).json()
    assert [r["contracted_licences"] for r in f["forecast"]] == [6000, 0, 0, 0, 0, 0]


# ---------- AI costs ----------


def chat(db, user: User, n: int, tokens: int = 1000, when: datetime | None = None):
    conv = AIConversation(user_id=user.id, title="Q")
    db.add(conv)
    db.flush()
    when = when or datetime.now(UTC) - timedelta(hours=1)
    for i in range(n):
        db.add(AIMessage(conversation_id=conv.id, role=ChatRole.user, content="secret question", created_at=when + timedelta(seconds=2 * i)))
        db.add(AIMessage(conversation_id=conv.id, role=ChatRole.assistant, content="answer", tokens=tokens,
                         created_at=when + timedelta(seconds=2 * i + 1)))
    db.commit()


def test_bulk_plan_lookup_matches_the_single_one(db_session, plans):
    now, day = datetime.now(UTC), datetime.now(DHAKA).date()
    plus, pro = billing.plan_by_slug(db_session, "plus"), billing.plan_by_slug(db_session, "pro")
    users = {n: make_student(db_session, f"{n}@example.com") for n in ("free", "pays", "lapsed", "licensed", "both", "unverified", "ended", "teaches")}
    paid(db_session, users["pays"], "plus", now - timedelta(days=3))
    paid(db_session, users["both"], "pro", now - timedelta(days=3))
    paid(db_session, users["lapsed"], "pro", now - timedelta(days=60)).status = SubscriptionStatus.active  # not expired by a visit yet

    def school(name, status, *licences):
        inst = Institution(name=name, kind=InstitutionKind.school, status=status, join_code=name)
        db_session.add(inst)
        db_session.flush()
        for plan, start, end in licences:
            db_session.add(InstitutionLicense(institution_id=inst.id, plan_id=plan.id, seats=10, starts_on=day + timedelta(days=start),
                                              ends_on=day + timedelta(days=end)))
        return inst

    good = school("GOOD", InstitutionStatus.verified, (pro, -30, 30), (plus, -5, 60))  # the newest running licence counts
    for name, inst in (("licensed", good), ("both", good), ("teaches", good),
                       ("unverified", school("WAIT", InstitutionStatus.pending, (pro, -5, 30))),
                       ("ended", school("OVER", InstitutionStatus.verified, (pro, -60, -1)))):
        db_session.add(InstitutionMember(institution_id=inst.id, user_id=users[name].id,
                                         role=MemberRole.teacher if name == "teaches" else MemberRole.student))
    db_session.commit()

    bulk = billing.effective_plans(db_session, [u.id for u in users.values()])
    got = {n: bulk[u.id].slug for n, u in users.items()}
    assert got == {"free": "free", "pays": "plus", "lapsed": "free", "licensed": "plus", "both": "pro", "unverified": "free",
                   "ended": "free", "teaches": "free"}
    assert got == {n: billing.effective_plan(db_session, u).slug for n, u in users.items()}
    assert billing.effective_plans(db_session, []) == {}


def test_ai_costs_by_plan_limits_and_cost_sources(client, db_session, plans):
    admin = staff(db_session)
    free, pro = make_student(db_session, "free@example.com"), make_student(db_session, "pro@example.com")
    paid(db_session, pro, "pro", datetime.now(UTC) - timedelta(days=3))
    chat(db_session, free, 30)  # hits the Free limit (30 a day)
    chat(db_session, pro, 10, tokens=3000)
    teacher = db_session.query(User).filter_by(email="admin@example.com").one()
    chat(db_session, teacher, 5)  # staff usage is left out

    r = client.get("/api/admin/revenue/ai-costs", headers=admin).json()
    assert r["messages"] == 40 and r["tokens"] == 60_000 and r["active_students"] == 2
    assert r["cost_source"] == "none" and r["cost"] is None
    by = {p["plan"]: p for p in r["plans"]}
    assert by["Free Student"]["students_at_limit"] == 1 and by["Free Student"]["limit_days"] == 1
    assert by["Student Pro"]["students_at_limit"] == 0 and by["Student Pro"]["share"] == 50.0
    assert len(r["daily"]) >= 30 and sum(d["tokens"] for d in r["daily"]) == 60_000

    est = client.get("/api/admin/revenue/ai-costs?rate=500", headers=admin).json()  # ৳500 per million tokens
    assert est["cost_source"] == "estimate" and est["cost"] == 30.0 and est["cost_per_message"] == 0.75
    assert {p["plan"]: p["cost"] for p in est["plans"]} == {"Free Student": 15.0, "Student Pro": 15.0}
    pro_row = next(p for p in est["plans"] if p["plan"] == "Student Pro")
    assert pro_row["cost_per_student_month"] == 15.0 and pro_row["cost_share_of_price"] == pytest.approx(3.8)

    db_session.add(Expense(category=ExpenseCategory.ai_api, description="Gemini", amount=120, incurred_on=date.today()))
    db_session.commit()
    act = client.get("/api/admin/revenue/ai-costs?rate=500", headers=admin).json()
    assert act["cost_source"] == "expenses" and act["cost"] == 120 and act["cost_per_million_tokens"] == 2000.0
    assert "secret" not in json.dumps(act)
    assert client.get("/api/admin/revenue/ai-costs?days=12", headers=admin).status_code == 422
    for days in (7, 30, 90):  # the page always sends the window
        week = client.get(f"/api/admin/revenue/ai-costs?days={days}", headers=admin)
        assert week.status_code == 200 and week.json()["days"] == days and week.json()["tokens"] == 60_000


# ---------- insights ----------

INSIGHT = {"headline": "Early days: three paying students and steady AI use.",
           "insights": [{"title": "Churn needs watching", "detail": "Two students lapsed last month.", "tone": "risk"},
                        {"title": "Upgrade", "detail": "One student moved to Pro.", "tone": "positive"},
                        {"title": "Odd tone", "detail": "x", "tone": "spicy"}],
           "actions": ["Send a renewal reminder coupon.", "  "]}


@pytest.fixture()
def fake_llm():
    fake = FakeLLM(quiz=INSIGHT)
    app.dependency_overrides[get_llm] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm, None)


def test_insights_rules_and_ai_summary(client, db_session, plans, fake_llm):
    history(db_session)
    admin = staff(db_session)
    free = make_student(db_session, "free@example.com")
    chat(db_session, free, 30)

    r = client.get("/api/admin/insights", headers=admin).json()
    keys = {x["key"] for x in r["rules"]}
    assert "upsell" in keys and "ai_cost_unknown" in keys and r["latest"] is None
    assert [x["tone"] for x in r["rules"]] == sorted((x["tone"] for x in r["rules"]), key=["risk", "watch", "positive", "info"].index)

    g = client.post("/api/admin/insights", headers=admin)
    assert g.status_code == 201, g.text
    out = g.json()
    assert out["headline"].startswith("Early days") and len(out["insights"]) == 3 and out["insights"][2]["tone"] == "watch"
    assert out["actions"] == ["Send a renewal reminder coupon."]
    # the model only ever sees aggregates
    sent = fake_llm.calls[0]["turns"][0].content
    assert "@" not in sent and "secret question" not in sent and "Asha" not in sent
    assert "Use only numbers that appear in the data" in fake_llm.calls[0]["system"]

    again = client.get("/api/admin/insights", headers=admin).json()
    assert again["latest"]["id"] == out["id"] and len(again["history"]) == 1
    assert client.get(f"/api/admin/insights/{out['id']}", headers=admin).json()["snapshot"]["kpis"]["paying_subscribers"] == 2


def test_insight_bad_model_output(client, db_session, plans, fake_llm):
    admin = staff(db_session)
    fake_llm.quiz = {"nope": True}
    r = client.post("/api/admin/insights", headers=admin)
    assert r.status_code == 502 and r.json()["error"]["code"] == "insight_failed"


def test_admin_only(client, db_session, plans):
    student(client)
    for path in ("/api/admin/revenue/forecast", "/api/admin/revenue/subscriptions", "/api/admin/revenue/ai-costs",
                 "/api/admin/insights", "/api/admin/revenue/performance?period=2026-01"):
        assert client.get(path).status_code == 403
    assert client.post("/api/admin/insights").status_code == 403


# ---------- performance report ----------


def test_performance_report_month_and_quarter(client, db_session, plans):
    history(db_session)
    admin = staff(db_session)
    m1 = month(-1).strftime("%Y-%m")
    r = client.get(f"/api/admin/revenue/performance?period={m1}", headers=admin)
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["complete"] is True and p["pnl"]["net_revenue"] == 399 + 199 and p["previous"]["net_revenue"] == 199
    assert p["changes"]["net_revenue"] == pytest.approx(200.5)
    assert p["subscriptions"]["upgrades"] == 1 and p["subscriptions"]["reactivated"] == 1 and p["mrr"]["end"] == 598

    q = (month(0).month - 1) // 3 + 1
    r = client.get(f"/api/admin/revenue/performance?period={month(0).year}-Q{q}", headers=admin).json()
    assert r["label"] == f"Q{q} {month(0).year}" and r["complete"] is False

    assert client.get("/api/admin/revenue/performance?period=2026-13", headers=admin).status_code == 422
    future = month(2).strftime("%Y-%m")
    assert client.get(f"/api/admin/revenue/performance?period={future}", headers=admin).json()["error"]["code"] == "future_period"


def test_never_reads_message_content_or_mindcare():
    for mod in (forecast, intelligence):
        src = inspect.getsource(mod)
        assert "MoodCheckin" not in src and "SupportRequest" not in src and "StudyTask" not in src
        assert "AIMessage.content" not in src
