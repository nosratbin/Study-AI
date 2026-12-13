"""Business & Revenue module, phase 1: plans, test-gateway checkout, SSLCommerz verification, invoices, admin views."""

import hashlib
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app.core.config import get_settings
from app.models import Invoice, Notification, Payment, Role, Subscription, User
from app.models.enums import PaymentStatus, SubscriptionStatus
from app.seed_plans import seed_plans
from app.services import billing as svc
from app.services.llm import get_llm
from app.main import app

from .fakes import FakeLLM
from .test_phase4 import logout, staff, student


@pytest.fixture()
def plans(db_session):
    seed_plans(db_session)


def me(db_session, email="ayesha@example.com") -> User:
    return db_session.query(User).filter_by(email=email).one()


def buy(client, plan="plus", cycle="monthly", outcome="paid"):
    r = client.post("/api/subscriptions", json={"plan_slug": plan, "billing_cycle": cycle})
    assert r.status_code == 201, r.text
    tran = r.json()["tran_id"]
    assert r.json()["checkout_url"].endswith(f"/billing/checkout/{tran}")
    done = client.post(f"/api/payments/{tran}/test-complete", json={"outcome": outcome})
    assert done.status_code == 200, done.text
    return done.json()


# ---------- plans ----------


def test_public_plans_list_hides_inactive_and_private(client, db_session, plans):
    r = client.get("/api/plans")
    assert r.status_code == 200
    slugs = [p["slug"] for p in r.json()]
    assert slugs == ["free", "plus", "pro", "institution"]
    plus = r.json()[1]
    assert plus["price_monthly"] == 199 and plus["price_yearly"] == 1990 and plus["highlight"]
    assert any(f["soon"] for f in r.json()[2]["features"])  # Pro: unshipped features are flagged, not sold

    headers = staff(db_session)
    pro_id = next(p["id"] for p in r.json() if p["slug"] == "pro")
    assert client.patch(f"/api/admin/plans/{pro_id}", json={"is_public": False}, headers=headers).status_code == 200
    assert [p["slug"] for p in client.get("/api/plans").json()] == ["free", "plus", "institution"]


def test_free_student_by_default_with_plan_ai_limit(client, db_session, plans):
    student(client)
    r = client.get("/api/billing/me")
    assert r.status_code == 200
    body = r.json()
    assert body["plan"]["slug"] == "free" and body["subscription"] is None
    assert body["ai_daily_limit"] == 30 and body["test_mode"] is True
    assert client.get("/api/ai/status").json()["daily_limit"] == 30


# ---------- test gateway checkout ----------


def test_buy_plus_activates_subscription_invoice_and_notification(client, db_session, plans):
    student(client)
    pay = buy(client, "plus", "monthly")
    assert pay["status"] == "paid" and pay["amount"] == 199 and pay["invoice_id"]

    body = client.get("/api/billing/me").json()
    assert body["plan"]["slug"] == "plus" and body["ai_daily_limit"] == 100
    sub = body["subscription"]
    start, end = datetime.fromisoformat(sub["current_period_start"]), datetime.fromisoformat(sub["current_period_end"])
    assert 28 <= (end - start).days <= 31

    inv = client.get(f"/api/billing/invoices/{pay['invoice_id']}").json()
    assert inv["amount"] == 199 and inv["plan_name"] == "Student Plus" and inv["billed_email"] == "ayesha@example.com"
    assert inv["number"].startswith("INV-") and "Test payment" in inv["note"]
    assert db_session.query(Notification).filter_by(user_id=me(db_session).id, link="/billing").count() == 1


def test_completing_twice_is_idempotent(client, db_session, plans):
    student(client)
    pay = buy(client)
    again = client.post(f"/api/payments/{pay['tran_id']}/test-complete", json={"outcome": "paid"})
    assert again.status_code == 200
    assert db_session.query(Invoice).count() == 1 and db_session.query(Subscription).count() == 1
    # A late "failed" can't undo a paid payment.
    assert client.post(f"/api/payments/{pay['tran_id']}/test-complete", json={"outcome": "failed"}).status_code == 409


def test_failed_and_cancelled_payments_do_not_upgrade(client, db_session, plans):
    student(client)
    assert buy(client, outcome="failed")["status"] == "failed"
    assert buy(client, outcome="canceled")["status"] == "canceled"
    body = client.get("/api/billing/me").json()
    assert body["plan"]["slug"] == "free" and len(body["payments"]) == 2
    assert db_session.query(Invoice).count() == 0


def test_renewing_same_plan_extends_and_switching_replaces(client, db_session, plans):
    student(client)
    buy(client, "plus", "monthly")
    first_end = datetime.fromisoformat(client.get("/api/billing/me").json()["subscription"]["current_period_end"])
    buy(client, "plus", "yearly")  # renewal: the year starts where the month ends
    sub = client.get("/api/billing/me").json()["subscription"]
    assert sub["billing_cycle"] == "yearly"
    assert datetime.fromisoformat(sub["current_period_end"]) - first_end >= timedelta(days=365)
    assert db_session.query(Subscription).count() == 1

    buy(client, "pro", "monthly")  # another plan replaces the current one from today
    body = client.get("/api/billing/me").json()
    assert body["plan"]["slug"] == "pro" and body["ai_daily_limit"] == 200
    states = sorted(s.status.value for s in db_session.query(Subscription))
    assert states == ["active", "canceled"]


def test_cancel_and_resume_keep_paid_period(client, db_session, plans):
    student(client)
    assert client.post("/api/subscriptions/cancel").status_code == 404  # nothing to cancel on Free
    buy(client)
    r = client.post("/api/subscriptions/cancel")
    assert r.status_code == 200 and r.json()["cancel_at_period_end"] is True
    assert client.get("/api/billing/me").json()["plan"]["slug"] == "plus"  # still paid up
    assert client.post("/api/subscriptions/resume").json()["cancel_at_period_end"] is False


def test_subscription_expires_back_to_free(client, db_session, plans):
    student(client)
    buy(client)
    sub = db_session.query(Subscription).one()
    sub.current_period_end = datetime.now(UTC) - timedelta(minutes=1)
    db_session.commit()
    body = client.get("/api/billing/me").json()
    assert body["plan"]["slug"] == "free" and body["subscription"] is None
    assert db_session.query(Subscription).one().status == SubscriptionStatus.expired


def test_plans_that_cannot_be_bought(client, db_session, plans):
    student(client)
    for slug in ("free", "institution"):
        r = client.post("/api/subscriptions", json={"plan_slug": slug, "billing_cycle": "monthly"})
        assert r.status_code == 400 and r.json()["error"]["code"] == "plan_not_purchasable"
    assert client.post("/api/subscriptions", json={"plan_slug": "nope", "billing_cycle": "monthly"}).status_code == 404


def test_only_owner_sees_and_completes_payment(client, db_session, plans):
    student(client)
    tran = client.post("/api/subscriptions", json={"plan_slug": "plus"}).json()["tran_id"]
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    assert client.get(f"/api/payments/{tran}").status_code == 404
    assert client.post(f"/api/payments/{tran}/test-complete", json={"outcome": "paid"}).status_code == 404


def test_staff_and_guests_cannot_buy(client, db_session, plans):
    headers = staff(db_session, role=Role.teacher, email="t@example.com")
    assert client.post("/api/subscriptions", json={"plan_slug": "plus"}, headers=headers).status_code == 403
    student(client)
    u = me(db_session)
    u.is_guest = True
    db_session.commit()
    r = client.post("/api/subscriptions", json={"plan_slug": "plus"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "guest_cannot_pay"


def test_minor_needs_guardian_consent(client, db_session, plans):
    student(client, birth_year=datetime.now().year - 15)
    profile = me(db_session).student_profile
    assert profile.is_minor
    profile.guardian_consent_at = None
    db_session.commit()
    r = client.post("/api/subscriptions", json={"plan_slug": "plus"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "guardian_consent_required"


def test_ai_limit_follows_plan(client, db_session, plans):
    llm = FakeLLM()
    app.dependency_overrides[get_llm] = lambda: llm
    student(client)
    free = svc.plan_by_slug(db_session, "free")
    free.limits = {"ai_messages_per_day": 2}
    db_session.commit()
    for _ in range(2):
        assert client.post("/api/ai/chat", json={"message": "What is AI?"}).status_code == 200
    r = client.post("/api/ai/chat", json={"message": "What is AI?"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "ai_daily_limit"
    buy(client, "plus")
    assert client.post("/api/ai/chat", json={"message": "What is AI?"}).status_code == 200


def test_plan_limit_never_exceeds_global_cap(client, db_session, plans, monkeypatch):
    student(client)
    monkeypatch.setattr(get_settings(), "ai_messages_per_day", 50)
    buy(client, "pro")
    assert client.get("/api/billing/me").json()["ai_daily_limit"] == 50


def test_test_gateway_refused_when_real_gateway_configured(client, db_session, plans, monkeypatch):
    student(client)
    tran = client.post("/api/subscriptions", json={"plan_slug": "plus"}).json()["tran_id"]
    monkeypatch.setattr(get_settings(), "payment_provider", "sslcommerz")
    r = client.post(f"/api/payments/{tran}/test-complete", json={"outcome": "paid"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_a_test_payment"


# ---------- SSLCommerz ----------


STORE_ID, STORE_PASS = "teststore", "secretpass"


@pytest.fixture()
def sslc(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "payment_provider", "sslcommerz")
    monkeypatch.setattr(s, "sslcommerz_store_id", STORE_ID)
    monkeypatch.setattr(s, "sslcommerz_store_password", STORE_PASS)
    monkeypatch.setattr(s, "sslcommerz_sandbox", True)
    state = {"validation": {}, "session_requests": [], "validation_requests": []}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/gwprocess/v4/api.php":
            form = parse_qs(request.content.decode())
            state["session_requests"].append(form)
            return httpx.Response(200, json={"status": "SUCCESS", "sessionkey": "SK1",
                                             "GatewayPageURL": "https://sandbox.sslcommerz.com/EasyCheckOut/testcde"})
        if request.url.path == "/validator/api/validationserverAPI.php":
            state["validation_requests"].append(dict(request.url.params))
            return httpx.Response(200, json=state["validation"])
        return httpx.Response(404)

    monkeypatch.setattr(svc, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handler)))
    return state


def signed(fields: dict) -> dict:
    """Sign a callback the way SSLCommerz does (md5 over verify_key fields + md5(store password), sorted)."""
    keys = list(fields)
    data = {**fields, "store_passwd": hashlib.md5(STORE_PASS.encode()).hexdigest()}
    raw = "&".join(f"{k}={data[k]}" for k in sorted(data))
    return {**fields, "verify_key": ",".join(keys), "verify_sign": hashlib.md5(raw.encode()).hexdigest()}


def test_sslcommerz_checkout_and_validated_success(client, db_session, plans, sslc):
    student(client)
    r = client.post("/api/subscriptions", json={"plan_slug": "plus", "billing_cycle": "monthly"})
    assert r.status_code == 201 and r.json()["provider"] == "sslcommerz"
    assert r.json()["checkout_url"].startswith("https://sandbox.sslcommerz.com/")
    tran = r.json()["tran_id"]
    sent = sslc["session_requests"][0]
    assert sent["total_amount"] == ["199.00"] and sent["currency"] == ["BDT"] and sent["tran_id"] == [tran]
    assert sent["success_url"][0].endswith("/api/payments/sslcommerz/return?outcome=success")

    sslc["validation"] = {"status": "VALID", "tran_id": tran, "amount": "199.00", "currency_type": "BDT",
                          "bank_tran_id": "B123", "card_type": "BKASH-BKash", "risk_level": "0"}
    post = signed({"tran_id": tran, "val_id": "V1", "amount": "199.00", "status": "VALID"})
    client.cookies.clear()  # the gateway's POST carries no session
    resp = client.post("/api/payments/sslcommerz/return?outcome=success", data=post, follow_redirects=False)
    assert resp.status_code == 303 and resp.headers["location"].endswith(f"/billing?payment={tran}")
    p = db_session.query(Payment).one()
    assert p.status == PaymentStatus.paid and p.provider_ref == "V1" and p.method == "BKASH-BKash"
    assert sslc["validation_requests"][0]["val_id"] == "V1"
    assert db_session.query(Subscription).one().status == SubscriptionStatus.active


def test_sslcommerz_amount_mismatch_is_rejected(client, db_session, plans, sslc):
    student(client)
    tran = client.post("/api/subscriptions", json={"plan_slug": "pro"}).json()["tran_id"]
    sslc["validation"] = {"status": "VALID", "tran_id": tran, "amount": "10.00", "currency_type": "BDT"}
    client.post("/api/payments/webhook", data={"tran_id": tran, "val_id": "V2"})
    p = db_session.query(Payment).one()
    assert p.status == PaymentStatus.failed and "did not match" in p.failure_reason
    assert db_session.query(Subscription).count() == 0


def test_sslcommerz_bad_signature_and_foreign_val_id(client, db_session, plans, sslc):
    student(client)
    tran = client.post("/api/subscriptions", json={"plan_slug": "plus"}).json()["tran_id"]
    post = signed({"tran_id": tran, "val_id": "V3", "amount": "199.00"})
    post["amount"] = "1.00"  # tampered after signing
    client.post("/api/payments/sslcommerz/return?outcome=success", data=post, follow_redirects=False)
    assert db_session.query(Payment).one().status == PaymentStatus.failed
    assert sslc["validation_requests"] == []  # never even asked the gateway

    tran2 = client.post("/api/subscriptions", json={"plan_slug": "plus"}).json()["tran_id"]
    # A val_id that paid some other order can't unlock this one.
    sslc["validation"] = {"status": "VALID", "tran_id": "SOMEONE-ELSE", "amount": "199.00", "currency_type": "BDT"}
    client.post("/api/payments/webhook", data={"tran_id": tran2, "val_id": "V4"})
    assert db_session.query(Payment).filter_by(tran_id=tran2).one().status == PaymentStatus.failed


def test_sslcommerz_cancel_and_unknown_tran(client, db_session, plans, sslc):
    student(client)
    tran = client.post("/api/subscriptions", json={"plan_slug": "plus"}).json()["tran_id"]
    client.post("/api/payments/sslcommerz/return?outcome=cancel", data={"tran_id": tran}, follow_redirects=False)
    assert db_session.query(Payment).one().status == PaymentStatus.canceled
    r = client.post("/api/payments/webhook", data={"tran_id": "NOPE", "val_id": "X"})
    assert r.status_code == 200


def test_sslcommerz_not_configured(client, db_session, plans, monkeypatch):
    monkeypatch.setattr(get_settings(), "payment_provider", "sslcommerz")
    monkeypatch.setattr(get_settings(), "sslcommerz_store_id", "")
    student(client)
    r = client.post("/api/subscriptions", json={"plan_slug": "plus"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "payments_not_configured"


def test_verify_sign_matches_reference_algorithm():
    post = signed({"tran_id": "IG1", "val_id": "V", "amount": "199.00", "status": "VALID"})
    assert svc.verify_sign(post, STORE_PASS)
    assert not svc.verify_sign(post, "wrong")
    assert not svc.verify_sign({"tran_id": "IG1"}, STORE_PASS)


def test_add_months_clamps_day():
    assert svc.add_months(datetime(2026, 1, 31, tzinfo=UTC), 1) == datetime(2026, 2, 28, tzinfo=UTC)
    assert svc.add_months(datetime(2027, 12, 15, tzinfo=UTC), 1) == datetime(2028, 1, 15, tzinfo=UTC)
    assert svc.add_months(datetime(2028, 2, 29, tzinfo=UTC), 12) == datetime(2029, 2, 28, tzinfo=UTC)


# ---------- admin ----------


def test_admin_overview_payments_and_plan_edits(client, db_session, plans):
    student(client)
    buy(client, "plus", "monthly")
    buy(client, "plus", "monthly", outcome="failed")
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    buy(client, "pro", "yearly")
    logout(client)

    headers = staff(db_session)
    o = client.get("/api/admin/revenue/overview", headers=headers).json()
    assert o["total_revenue"] == 199 + 3990 and o["revenue_30d"] == 199 + 3990
    assert o["active_subscribers"] == 2 and o["paid_transactions"] == 2 and o["failed_transactions_30d"] == 1
    assert o["mrr"] == round(199 + 3990 / 12) and o["arr"] == o["mrr"] * 12 and o["test_mode"] is True
    assert {p["slug"]: p["active_subscribers"] for p in o["plans"]} == {"free": 0, "plus": 1, "pro": 1, "institution": 0}
    assert sum(d["amount"] for d in o["daily_revenue"]) == 199 + 3990 and len(o["daily_revenue"]) == 30

    pays = client.get("/api/admin/payments", headers=headers).json()
    assert len(pays) == 3 and {p["user_email"] for p in pays} == {"ayesha@example.com", "rafi@example.com"}
    assert len(client.get("/api/admin/payments?status=failed", headers=headers).json()) == 1

    plans_ = client.get("/api/admin/plans", headers=headers).json()
    plus = next(p for p in plans_ if p["slug"] == "plus")
    assert plus["active_subscribers"] == 1
    r = client.patch(f"/api/admin/plans/{plus['id']}", headers=headers,
                     json={"price_monthly": 249, "features": [{"label": "AI Tutor: 120 messages a day"}], "limits": {"ai_messages_per_day": 120}})
    assert r.status_code == 200 and r.json()["price_monthly"] == 249 and r.json()["limits"]["ai_messages_per_day"] == 120
    free = next(p for p in plans_ if p["slug"] == "free")
    assert client.patch(f"/api/admin/plans/{free['id']}", headers=headers, json={"price_monthly": 99}).status_code == 400
    r = client.post("/api/admin/plans", headers=headers, json={"slug": "plus", "name": "Dup"})
    assert r.status_code == 409
    r = client.post("/api/admin/plans", headers=headers, json={"slug": "ramadan", "name": "Ramadan Special", "price_monthly": 99})
    assert r.status_code == 201
    from app.models import AuditLog
    assert {a.action for a in db_session.query(AuditLog)} >= {"plan.update", "plan.create"}


def test_billing_admin_routes_are_admin_only(client, db_session, plans):
    student(client)
    for path in ("/api/admin/revenue/overview", "/api/admin/payments", "/api/admin/plans"):
        assert client.get(path).status_code == 403
    teacher = staff(db_session, role=Role.teacher, email="t@example.com")
    assert client.get("/api/admin/revenue/overview", headers=teacher).status_code == 403


def test_invoice_visible_to_owner_and_admin_only(client, db_session, plans):
    student(client)
    inv = buy(client)["invoice_id"]
    logout(client)
    student(client, email="rafi@example.com", name="Rafi Islam")
    assert client.get(f"/api/billing/invoices/{inv}").status_code == 404
    logout(client)
    assert client.get(f"/api/billing/invoices/{inv}", headers=staff(db_session)).status_code == 200


def test_checkout_url_uses_web_app(client, db_session, plans):
    student(client)
    r = client.post("/api/subscriptions", json={"plan_slug": "plus"})
    assert urlparse(r.json()["checkout_url"]).path.startswith("/billing/checkout/")
