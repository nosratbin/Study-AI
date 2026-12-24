"""Business & Revenue phase 2: coupons, scholarships, refunds, expenses, financial reports and revenue KPIs."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import update

from app.models import AuditLog, CouponRedemption, Notification, Payment, Role, Subscription, User
from app.models.enums import PaymentStatus, SubscriptionStatus
from app.seed_plans import seed_plans

from .test_billing import buy, me
from .test_phase4 import logout, staff, student


@pytest.fixture()
def plans(db_session):
    seed_plans(db_session)


def coupon(client, headers, **kw):
    body = {"code": "SAVE20", "kind": "percent", "value": 20, **kw}
    r = client.post("/api/admin/coupons", headers=headers, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def checkout(client, plan="plus", cycle="monthly", code=None):
    return client.post("/api/subscriptions", json={"plan_slug": plan, "billing_cycle": cycle, "coupon_code": code})


def pay(client, tran, outcome="paid"):
    r = client.post(f"/api/payments/{tran}/test-complete", json={"outcome": outcome})
    assert r.status_code == 200, r.text
    return r.json()


# ---------- coupons ----------


def test_percent_coupon_discounts_and_is_redeemed_on_payment(client, db_session, plans):
    admin = staff(db_session)
    coupon(client, admin, description="Launch offer")
    student(client)
    q = client.post("/api/billing/quote", json={"plan_slug": "plus", "billing_cycle": "monthly", "coupon_code": "save20"})
    assert q.status_code == 200, q.text
    assert (q.json()["list_amount"], q.json()["discount_amount"], q.json()["amount"], q.json()["coupon_code"]) == (199, 39, 160, "SAVE20")

    r = checkout(client, code=" save20 ")
    assert r.status_code == 201
    tran = r.json()["tran_id"]
    assert db_session.query(CouponRedemption).count() == 0  # not used until paid
    p = pay(client, tran)
    assert p["amount"] == 160 and p["list_amount"] == 199 and p["discount_amount"] == 39 and p["coupon_code"] == "SAVE20"
    inv = client.get(f"/api/billing/invoices/{p['invoice_id']}").json()
    assert inv["amount"] == 160 and inv["discount_amount"] == 39 and inv["coupon_code"] == "SAVE20"
    assert db_session.query(CouponRedemption).one().discount_amount == 39

    # per-user limit (1): the same student can't use it again
    r = checkout(client, code="SAVE20")
    assert r.status_code == 400 and r.json()["error"]["code"] == "coupon_invalid"


def test_open_checkouts_cannot_redeem_a_coupon_past_its_limits(client, db_session, plans):
    admin = staff(db_session)
    coupon(client, admin, code="ONCE", max_redemptions=1)
    coupon(client, admin, code="MINE")  # per_user_limit 1
    student(client)
    first = checkout(client, "plus", code="MINE")
    assert first.status_code == 201, first.text
    second = checkout(client, "pro", code="MINE")  # a second tab, before paying the first
    assert second.status_code == 400 and second.json()["error"]["code"] == "coupon_invalid"
    a = checkout(client, "plus", code="ONCE")
    assert a.status_code == 201, a.text
    logout(client)

    student(client, email="rafi@example.com")
    b = checkout(client, "plus", code="ONCE")  # the only place is held by the first student's open checkout
    assert b.status_code == 400 and b.json()["error"]["code"] == "coupon_invalid"
    # Once the held checkout is abandoned past the window, the place frees up.
    p = db_session.query(Payment).filter_by(tran_id=a.json()["tran_id"]).one()
    p.created_at = datetime(2020, 1, 1, tzinfo=UTC)
    db_session.commit()
    assert checkout(client, "plus", code="ONCE").status_code == 201


def test_coupon_rules(client, db_session, plans):
    admin = staff(db_session)
    now = datetime.now(UTC)
    coupon(client, admin, code="PROONLY", plan_slugs=["pro"])
    coupon(client, admin, code="YEARLY", cycles=["yearly"], kind="fixed", value=500)
    coupon(client, admin, code="LATER", starts_at=(now + timedelta(days=2)).isoformat())
    coupon(client, admin, code="OLD", starts_at=(now - timedelta(days=9)).isoformat(), ends_at=(now - timedelta(days=1)).isoformat())
    coupon(client, admin, code="ONCE", max_redemptions=1)
    off = coupon(client, admin, code="OFF")
    assert client.patch(f"/api/admin/coupons/{off['id']}", headers=admin, json={"is_active": False}).status_code == 200
    coupon(client, admin, code="HUGE", kind="fixed", value=10_000)

    student(client)
    def err(plan, cycle, code):
        r = client.post("/api/billing/quote", json={"plan_slug": plan, "billing_cycle": cycle, "coupon_code": code})
        assert r.status_code == 400, r.text
        return r.json()["error"]["message"]

    assert "doesn't apply to Student Plus" in err("plus", "monthly", "PROONLY")
    assert "yearly" in err("plus", "monthly", "YEARLY")
    assert "isn't active yet" in err("plus", "monthly", "LATER")
    assert "expired" in err("plus", "monthly", "OLD")
    assert "isn't valid" in err("plus", "monthly", "OFF")
    assert "isn't valid" in err("plus", "monthly", "NOPE")
    q = client.post("/api/billing/quote", json={"plan_slug": "plus", "billing_cycle": "yearly", "coupon_code": "YEARLY"}).json()
    assert q["amount"] == 1990 - 500
    # A discount never takes the price below the gateway's 10 BDT minimum.
    assert client.post("/api/billing/quote", json={"plan_slug": "plus", "billing_cycle": "monthly", "coupon_code": "HUGE"}).json()["amount"] == 10

    pay(client, checkout(client, code="ONCE").json()["tran_id"])
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    assert "fully used" in err("plus", "monthly", "ONCE")


def test_abandoned_checkout_does_not_use_coupon(client, db_session, plans):
    admin = staff(db_session)
    coupon(client, admin, code="ONCE", max_redemptions=1)
    student(client)
    pay(client, checkout(client, code="ONCE").json()["tran_id"], "failed")
    started = checkout(client, code="ONCE").json()["tran_id"]  # started, never finished
    db_session.query(Payment).filter_by(tran_id=started).one().created_at = datetime.now(UTC) - timedelta(hours=1)
    db_session.commit()
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    assert checkout(client, code="ONCE").status_code == 201


def test_coupon_admin_validation(client, db_session, plans):
    admin = staff(db_session)
    r = client.post("/api/admin/coupons", headers=admin, json={"code": "FREE", "kind": "percent", "value": 100})
    assert r.status_code == 422  # 100% coupons are scholarships
    coupon(client, admin)
    assert client.post("/api/admin/coupons", headers=admin, json={"code": "save20", "kind": "percent", "value": 5}).status_code == 409
    listed = client.get("/api/admin/coupons", headers=admin).json()
    assert listed[0]["code"] == "SAVE20" and listed[0]["redemptions"] == 0
    student(client)
    assert client.get("/api/admin/coupons").status_code == 403


# ---------- scholarships ----------


def test_scholarship_grants_free_sponsored_access(client, db_session, plans):
    student(client)
    logout(client)
    admin = staff(db_session)
    r = client.post("/api/admin/scholarships", headers=admin,
                    json={"email": "AYESHA@example.com", "plan_slug": "pro", "months": 3, "sponsor": "BRAC", "note": "Merit"})
    assert r.status_code == 201, r.text
    g = r.json()
    assert g["status"] == "active" and g["plan_name"] == "Student Pro" and g["sponsor"] == "BRAC"
    assert db_session.query(Payment).count() == 0  # no payment, no revenue

    u = me(db_session)
    assert db_session.query(Notification).filter_by(user_id=u.id, kind="achievement").count() == 1
    # Already on a plan: no second grant.
    again = client.post("/api/admin/scholarships", headers=admin, json={"email": "ayesha@example.com", "plan_slug": "plus", "months": 1})
    assert again.status_code == 409

    o = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert o["sponsored_subscribers"] == 1 and o["paying_subscribers"] == 0 and o["mrr"] == 0

    from app.core.security import create_token
    sh = {"Authorization": f"Bearer {create_token(u.id, u.role, 0, 'access')}"}
    body = client.get("/api/billing/me", headers=sh).json()
    assert body["plan"]["slug"] == "pro" and body["ai_daily_limit"] == 200
    assert body["subscription"]["sponsored"] is True and body["subscription"]["sponsor"] == "BRAC"
    r = client.post("/api/subscriptions", headers=sh, json={"plan_slug": "plus"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "scholarship_active"

    rv = client.post(f"/api/admin/scholarships/{g['id']}/revoke", headers=admin)
    assert rv.json()["status"] == "revoked"
    assert client.get("/api/billing/me", headers=sh).json()["plan"]["slug"] == "free"
    assert {a.action for a in db_session.query(AuditLog)} >= {"scholarship.grant", "scholarship.revoke"}


def test_scholarship_rejects_staff_unknown_and_free(client, db_session, plans):
    admin = staff(db_session)
    staff(db_session, role=Role.teacher, email="t@example.com")
    post = lambda **kw: client.post("/api/admin/scholarships", headers=admin, json={"plan_slug": "plus", "months": 1, **kw})
    assert post(email="t@example.com").status_code == 400
    assert post(email="nobody@example.com").status_code == 404
    student(client)
    logout(client)
    assert client.post("/api/admin/scholarships", headers=admin, json={"email": "ayesha@example.com", "plan_slug": "free", "months": 1}).status_code == 400


# ---------- refunds ----------


def test_refund_takes_back_access_and_revenue(client, db_session, plans):
    student(client)
    p = buy(client, "plus", "monthly")
    logout(client)
    admin = staff(db_session)
    pid = db_session.query(Payment).one().id
    r = client.post(f"/api/admin/payments/{pid}/refund", headers=admin, json={"reason": "Bought by mistake"})
    assert r.status_code == 200, r.text
    assert r.json()["payment"]["status"] == "refunded" and r.json()["manual_refund_required"] is False
    assert db_session.query(Subscription).one().status == SubscriptionStatus.canceled
    o = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert o["total_revenue"] == 0 and o["refunds_30d"] == 199 and o["paid_transactions"] == 1 and o["mrr"] == 0
    again = client.post(f"/api/admin/payments/{pid}/refund", headers=admin, json={"reason": "again"})
    assert again.status_code == 409
    inv = client.get(f"/api/billing/invoices/{p['invoice_id']}", headers=admin).json()
    assert inv["status"] == "refunded"


def test_refunding_a_renewal_only_removes_that_period(client, db_session, plans):
    student(client)
    buy(client, "plus", "monthly")
    end_one = db_session.query(Subscription).one().current_period_end
    buy(client, "plus", "yearly")
    logout(client)
    admin = staff(db_session)
    renewal = db_session.query(Payment).filter_by(billing_cycle="yearly").one()
    client.post(f"/api/admin/payments/{renewal.id}/refund", headers=admin, json={"reason": "Changed mind"})
    sub = db_session.query(Subscription).one()
    db_session.refresh(sub)
    assert sub.status == SubscriptionStatus.active
    assert abs((sub.current_period_end.replace(tzinfo=UTC) - end_one.replace(tzinfo=UTC)).total_seconds()) < 5


def test_a_refund_that_another_request_already_made_is_refused(client, db_session, plans):
    student(client)
    buy(client, "plus", "monthly")
    buy(client, "plus", "yearly")
    logout(client)
    admin = staff(db_session)
    held = db_session.query(Payment).filter_by(billing_cycle="monthly").one()
    end = db_session.query(Subscription).one().current_period_end
    db_session.execute(update(Payment).where(Payment.id == held.id).values(status=PaymentStatus.refunded).execution_options(synchronize_session=False))
    assert held.status == PaymentStatus.paid  # what a second click, sent at the same moment, still believes
    r = client.post(f"/api/admin/payments/{held.id}/refund", headers=admin, json={"reason": "Double click"})
    assert r.status_code == 409
    assert db_session.query(Subscription).one().current_period_end == end  # the month isn't taken back twice


# ---------- expenses and reports ----------


def test_expenses_crud_and_kpis(client, db_session, plans):
    admin = staff(db_session)
    today = date.today()
    e = client.post("/api/admin/expenses", headers=admin, json={"category": "ai_api", "description": "Gemini API", "vendor": "Google",
                                                                "amount": 1200, "incurred_on": today.isoformat()})
    assert e.status_code == 201, e.text
    client.post("/api/admin/expenses", headers=admin, json={"category": "marketing", "description": "Facebook ads", "amount": 800,
                                                            "incurred_on": today.isoformat()})
    old = client.post("/api/admin/expenses", headers=admin, json={"category": "hosting", "description": "Old server", "amount": 999,
                                                                  "incurred_on": (today - timedelta(days=90)).isoformat()}).json()
    assert len(client.get("/api/admin/expenses", headers=admin).json()) == 3
    assert len(client.get("/api/admin/expenses?category=marketing", headers=admin).json()) == 1
    assert client.patch(f"/api/admin/expenses/{e.json()['id']}", headers=admin, json={"amount": 1500}).json()["amount"] == 1500
    assert client.delete(f"/api/admin/expenses/{old['id']}", headers=admin).status_code == 204

    student(client)
    buy(client, "pro", "monthly")
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    logout(client)
    o = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert o["expenses_30d"] == 2300 and o["revenue_30d"] == 399 and o["gross_profit_30d"] == 399 - 2300
    assert o["students"] == 2 and o["conversion_rate"] == 50.0
    assert o["new_paying_30d"] == 1 and o["cac_30d"] == 800
    assert o["ai_cost_per_student_30d"] == 750.0
    assert o["churn_rate_30d"] == 0 and o["ltv"] is None and o["arpu"] == 399


def test_churn_counts_lapsed_paying_students(client, db_session, plans):
    student(client)
    buy(client, "plus")
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    buy(client, "plus")
    logout(client)
    rafi = db_session.query(User).filter_by(email="rafi@example.com").one()
    sub = db_session.query(Subscription).filter_by(user_id=rafi.id).one()
    sub.current_period_end = datetime.now(UTC) - timedelta(days=1)
    db_session.commit()
    o = client.get("/api/admin/revenue/overview", headers=staff(db_session)).json()
    assert o["paying_subscribers"] == 1 and o["churn_rate_30d"] == 50.0
    assert o["ltv"] == round(199 / 0.5)


def test_monthly_quarterly_annual_reports_and_csv(client, db_session, plans):
    admin = staff(db_session)
    student(client)
    buy(client, "plus", "monthly")
    buy(client, "pro", "yearly")
    logout(client)
    refund_id = db_session.query(Payment).filter_by(billing_cycle="monthly").one().id
    client.post(f"/api/admin/payments/{refund_id}/refund", headers=admin, json={"reason": "Duplicate"})
    today = datetime.now(UTC) + timedelta(hours=6)  # Bangladesh day
    client.post("/api/admin/expenses", headers=admin, json={"category": "hosting", "description": "Railway", "amount": 500,
                                                            "incurred_on": today.date().isoformat()})

    r = client.get("/api/admin/revenue/reports?period=monthly", headers=admin).json()
    assert len(r["rows"]) == 12 and r["year"] == today.year
    month = r["rows"][today.month - 1]
    assert month["gross_revenue"] == 199 + 3990 and month["refunds"] == 199 and month["net_revenue"] == 3990
    assert month["expenses"]["hosting"] == 500 and month["total_expenses"] == 500 and month["profit"] == 3490
    assert month["transactions"] == 2 and month["new_paying_students"] == 1
    assert r["totals"]["profit"] == 3490

    q = client.get("/api/admin/revenue/reports?period=quarterly", headers=admin).json()
    assert len(q["rows"]) == 4 and q["rows"][(today.month - 1) // 3]["net_revenue"] == 3990
    a = client.get("/api/admin/revenue/reports?period=annual", headers=admin).json()
    assert len(a["rows"]) == 5 and a["rows"][-1]["label"] == str(today.year) and a["rows"][-1]["profit"] == 3490

    csv = client.get("/api/admin/revenue/reports.csv?period=quarterly", headers=admin)
    assert csv.status_code == 200 and csv.headers["content-type"].startswith("text/csv")
    lines = csv.text.strip().splitlines()
    assert lines[0].startswith("Period,From,To,Gross revenue") and lines[-1].startswith("Total,,,4189,0,0,199,3990")
    assert client.get("/api/admin/revenue/reports?period=weekly", headers=admin).status_code == 422


def test_phase2_admin_routes_are_admin_only(client, db_session, plans):
    student(client)
    for path in ("/api/admin/coupons", "/api/admin/scholarships", "/api/admin/expenses", "/api/admin/revenue/reports",
                 "/api/admin/revenue/reports.csv"):
        assert client.get(path).status_code == 403, path
    assert client.post("/api/admin/expenses", json={"category": "other", "description": "x y", "amount": 1,
                                                    "incurred_on": "2026-01-01"}).status_code == 403


def test_null_leaves_required_fields_alone_and_clears_optional_ones(client, db_session):
    seed_plans(db_session)
    admin = staff(db_session)
    c = coupon(client, admin, max_redemptions=5)
    r = client.patch(f"/api/admin/coupons/{c['id']}", headers=admin, json={"per_user_limit": None, "is_active": None, "max_redemptions": None})
    assert r.status_code == 200 and r.json()["is_active"] and r.json()["max_redemptions"] is None
    e = client.post("/api/admin/expenses", headers=admin, json={"category": "hosting", "description": "Server", "vendor": "Host", "amount": 500,
                                                               "incurred_on": "2026-01-05"}).json()
    r = client.patch(f"/api/admin/expenses/{e['id']}", headers=admin, json={"amount": None, "vendor": None})
    assert r.status_code == 200 and r.json()["amount"] == 500 and r.json()["vendor"] is None
    plan = client.get("/api/admin/plans", headers=admin).json()[1]
    r = client.patch(f"/api/admin/plans/{plan['id']}", headers=admin, json={"name": None, "limits": None, "features": None})
    assert r.status_code == 200 and r.json()["name"] == plan["name"] and r.json()["features"] == plan["features"]
