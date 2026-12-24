"""Business & Revenue phase 3: institutions, licences, membership, bulk enrolment, the portal and partners."""

import re
from datetime import UTC, date, datetime, timedelta

import pytest

from app.models import AuditLog, Certificate, Course, InstitutionMember, Notification, Role, User
from app.models.enums import EducationLevel
from app.seed_plans import seed_plans
from app.services import institutions as svc
from app.services.email import OUTBOX

from .test_billing import buy, me
from .test_phase4 import logout, staff, student


@pytest.fixture()
def plans(db_session):
    seed_plans(db_session)


def today() -> date:
    return svc.today()


def make_institution(client, admin, **kw):
    r = client.post("/api/admin/institutions", headers=admin,
                    json={"name": "Dhaka Model School", "kind": "school", "district": "Dhaka", "status": "verified",
                          "contact_name": "Head Teacher", "contact_email": "head@school.example", **kw})
    assert r.status_code == 201, r.text
    return r.json()


def make_license(client, admin, inst_id, seats=2, amount=12000, plan="pro", start=None, end=None):
    start = start or today() - timedelta(days=1)
    end = end or start + timedelta(days=364)
    r = client.post(f"/api/admin/institutions/{inst_id}/licenses", headers=admin,
                    json={"plan_slug": plan, "seats": seats, "amount": amount, "starts_on": str(start), "ends_on": str(end)})
    assert r.status_code == 201, r.text
    return r.json()


def teacher(db_session, client, admin, inst_id, email="teacher@school.example", role="admin"):
    h = staff(db_session, role=Role.teacher, email=email, verified=False)
    r = client.post(f"/api/admin/institutions/{inst_id}/staff", headers=admin, json={"email": email, "role": role})
    assert r.status_code == 200, r.text
    return h


def join(client, code):
    return client.post("/api/institution/join", json={"code": code})


# ---------- admin: institutions & licences ----------


def test_create_verify_and_license(client, db_session, plans):
    admin = staff(db_session)
    pending = make_institution(client, admin, name="Pending College", kind="college", status="pending")
    assert pending["status"] == "pending" and pending["join_code"] is None and pending["license"] is None

    r = client.patch(f"/api/admin/institutions/{pending['id']}", headers=admin, json={"status": "verified"})
    assert r.json()["status"] == "verified" and re.fullmatch(r"[A-Z2-9]{8}", r.json()["join_code"]) and r.json()["verified_at"]

    lic = make_license(client, admin, pending["id"], seats=50, amount=60000)
    assert lic["state"] == "active" and lic["seats_used"] == 0 and lic["paid_at"] is None and lic["invoice_number"] is None
    # overlapping dates are refused
    r = client.post(f"/api/admin/institutions/{pending['id']}/licenses", headers=admin,
                    json={"plan_slug": "pro", "seats": 5, "amount": 0, "starts_on": str(today()), "ends_on": str(today())})
    assert r.status_code == 409 and r.json()["error"]["code"] == "license_overlap"
    # the free plan can't be licensed; dates must be in order
    r = client.post(f"/api/admin/institutions/{pending['id']}/licenses", headers=admin,
                    json={"plan_slug": "free", "seats": 5, "amount": 0, "starts_on": "2030-01-01", "ends_on": "2030-02-01"})
    assert r.status_code == 404
    r = client.post(f"/api/admin/institutions/{pending['id']}/licenses", headers=admin,
                    json={"plan_slug": "pro", "seats": 5, "amount": 0, "starts_on": "2030-02-01", "ends_on": "2030-01-01"})
    assert r.status_code == 422

    listed = client.get("/api/admin/institutions", headers=admin).json()
    assert [i["name"] for i in listed] == ["Pending College"] and listed[0]["license"]["seats"] == 50
    assert client.get("/api/admin/institutions?status=pending", headers=admin).json() == []
    assert db_session.query(AuditLog).filter(AuditLog.action.like("institution.%")).count() >= 2
    assert db_session.query(AuditLog).filter_by(action="license.create").count() == 1


def test_admin_only(client, db_session, plans):
    student(client)
    assert client.get("/api/admin/institutions").status_code == 403
    assert client.get("/api/admin/partners").status_code == 403
    assert client.get("/api/institution/portal").status_code == 403


def test_payment_invoice_renew_cancel(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    t = teacher(db_session, client, admin, inst["id"])
    lic = make_license(client, admin, inst["id"], seats=10, amount=24000)

    assert client.get(f"/api/institution/licenses/{lic['id']}/invoice", headers=admin).status_code == 409  # not paid yet
    r = client.post(f"/api/admin/licenses/{lic['id']}/payment", headers=admin, json={"method": "bank_transfer", "reference": "TT-881"})
    assert r.status_code == 200, r.text
    paid = r.json()
    assert paid["paid_at"] and re.fullmatch(r"INS-\d{6}-[0-9A-F]{6}", paid["invoice_number"]) and paid["payment_ref"] == "TT-881"
    assert client.post(f"/api/admin/licenses/{lic['id']}/payment", headers=admin, json={"method": "cash"}).status_code == 409
    # the amount of a paid licence is fixed; seats can still change
    assert client.patch(f"/api/admin/licenses/{lic['id']}", headers=admin, json={"amount": 1}).status_code == 409
    assert client.patch(f"/api/admin/licenses/{lic['id']}", headers=admin, json={"seats": 12}).json()["seats"] == 12

    # the institution admin was told and can open the invoice; a student can't
    tid = db_session.query(User).filter_by(email="teacher@school.example").one().id
    assert db_session.query(Notification).filter_by(user_id=tid, title="Licence payment received").count() == 1
    inv = client.get(f"/api/institution/licenses/{lic['id']}/invoice", headers=t).json()
    assert inv["license"]["amount"] == 24000 and inv["billed_to"] == "Head Teacher" and inv["institution"]["name"] == "Dhaka Model School"
    student(client)
    assert client.get(f"/api/institution/licenses/{lic['id']}/invoice").status_code == 404
    logout(client)

    r = client.post(f"/api/admin/licenses/{lic['id']}/renew", headers=admin, json={"months": 12})
    assert r.status_code == 201, r.text
    nxt = r.json()
    assert nxt["state"] == "scheduled" and nxt["starts_on"] == str(date.fromisoformat(lic["ends_on"]) + timedelta(days=1))
    assert nxt["seats"] == 12 and nxt["amount"] == 24000 and nxt["paid_at"] is None and nxt["renewed_from_id"] == lic["id"]
    assert client.post(f"/api/admin/licenses/{lic['id']}/renew", headers=admin, json={}).json()["error"]["code"] == "already_renewed"

    r = client.patch(f"/api/admin/licenses/{lic['id']}", headers=admin, json={"ends_on": nxt["ends_on"]})  # would run over the renewal
    assert r.status_code == 409 and r.json()["error"]["code"] == "license_overlap"
    listed = client.get("/api/admin/institutions?q=model_school", headers=admin).json()
    assert listed == []  # "_" is a letter here, not a wildcard
    assert client.get("/api/admin/institutions?q=model", headers=admin).json()[0]["license"]["id"] == lic["id"]

    c = client.post(f"/api/admin/licenses/{nxt['id']}/cancel", headers=admin).json()
    assert c["state"] == "canceled"
    assert client.patch(f"/api/admin/licenses/{lic['id']}", headers=admin, json={"ends_on": nxt["ends_on"]}).status_code == 200
    detail = client.get(f"/api/admin/institutions/{inst['id']}", headers=admin).json()
    assert len(detail["licenses"]) == 2 and detail["staff_members"][0]["role"] == "admin"


# ---------- membership & entitlement ----------


def test_student_joins_with_code_and_gets_the_licence_plan(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    teacher(db_session, client, admin, inst["id"])
    make_license(client, admin, inst["id"], seats=1, plan="pro")

    student(client)
    assert client.get("/api/billing/me").json()["plan"]["slug"] == "free"
    assert join(client, "WRONG123").status_code == 404
    code = inst["join_code"]
    r = join(client, f" {code[:4].lower()}-{code[4:].lower()} ")
    assert r.status_code == 200, r.text
    m = r.json()["membership"]
    assert m["role"] == "student" and m["plan_name"] == "Student Pro" and m["institution"]["name"] == "Dhaka Model School"
    assert r.json()["can_manage"] is False

    b = client.get("/api/billing/me").json()
    assert b["plan"]["slug"] == "pro" and b["institution"]["plan_name"] == "Student Pro"
    assert b["ai_daily_limit"] == 200
    # the licence already covers Pro, so buying Plus or Pro is refused
    r = client.post("/api/subscriptions", json={"plan_slug": "plus", "billing_cycle": "monthly"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "institution_covered"
    assert join(client, code).json()["error"]["code"] == "already_member"
    tid = db_session.query(User).filter_by(email="teacher@school.example").one().id
    assert db_session.query(Notification).filter_by(user_id=tid, title="A student joined").count() == 1
    logout(client)

    # one seat only
    student(client, email="second@example.com", name="Second Student")
    r = join(client, code)
    assert r.status_code == 409 and r.json()["error"]["code"] == "seats_full"


def test_plan_follows_licence_and_verification(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    lic = make_license(client, admin, inst["id"], plan="plus")
    student(client)
    assert join(client, inst["join_code"]).status_code == 200
    assert client.get("/api/billing/me").json()["plan"]["slug"] == "plus"

    # a student's own better plan wins over the licence plan
    buy(client, plan="pro")
    assert client.get("/api/billing/me").json()["plan"]["slug"] == "pro"

    # suspension or cancelation removes the licence plan at once
    db_session.query(User).filter_by(email="ayesha@example.com").one()
    u = me(db_session)
    assert svc.covering_license(db_session, u) is not None
    client.patch(f"/api/admin/institutions/{inst['id']}", headers=admin, json={"status": "suspended"})
    assert svc.covering_license(db_session, u) is None
    client.patch(f"/api/admin/institutions/{inst['id']}", headers=admin, json={"status": "verified"})
    client.post(f"/api/admin/licenses/{lic['id']}/cancel", headers=admin)
    assert svc.covering_license(db_session, u) is None


def test_join_rules(client, db_session, plans):
    admin = staff(db_session)
    no_lic = make_institution(client, admin, name="No Licence School")
    student(client)
    assert join(client, no_lic["join_code"]).json()["error"]["code"] == "no_active_license"
    # a licence that starts later doesn't count yet
    make_license(client, admin, no_lic["id"], start=today() + timedelta(days=3))
    assert join(client, no_lic["join_code"]).json()["error"]["code"] == "no_active_license"

    other = make_institution(client, admin, name="Other School")
    make_license(client, admin, other["id"])
    assert join(client, other["join_code"]).status_code == 200
    r = join(client, no_lic["join_code"])
    assert r.json()["error"]["code"] in ("member_elsewhere", "no_active_license")
    assert client.post("/api/institution/leave").json()["membership"] is None
    assert db_session.query(InstitutionMember).count() == 0


def test_bulk_invites_need_consent(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    t = teacher(db_session, client, admin, inst["id"])
    make_license(client, admin, inst["id"], seats=5)
    student(client, email="rafi@example.com", name="Rafi")
    logout(client)
    OUTBOX.clear()

    r = client.post("/api/institution/portal/invites", headers=t, json={
        "emails": "rafi@example.com, new.student@example.com\nnot-an-email; RAFI@example.com admin@example.com", "role": "student"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["invited"] == ["rafi@example.com", "new.student@example.com"] and out["seats_left"] == 5
    reasons = {s["email"]: s["reason"] for s in out["skipped"]}
    assert reasons["not-an-email"] == "Not a valid email address" and "staff account" in reasons["admin@example.com"]
    assert {m.to for m in OUTBOX} == {"rafi@example.com", "new.student@example.com"}
    again = client.post("/api/institution/portal/invites", headers=t, json={"emails": "rafi@example.com"}).json()
    assert again["invited"] == [] and again["skipped"][0]["reason"] == "Already invited"
    # nobody is enrolled until they accept
    assert db_session.query(InstitutionMember).filter_by(role="student").count() == 0

    assert client.post("/api/auth/login", json={"email": "rafi@example.com", "password": "secret123"}).status_code == 200
    mine = client.get("/api/institution/me").json()
    assert len(mine["invites"]) == 1 and mine["invites"][0]["institution"]["name"] == "Dhaka Model School"
    r = client.post(f"/api/institution/invites/{mine['invites'][0]['id']}/accept")
    assert r.status_code == 200 and r.json()["membership"]["role"] == "student" and r.json()["invites"] == []
    logout(client)

    members = client.get("/api/institution/portal/members", headers=t).json()
    assert [i["email"] for i in members["invites"]] == ["new.student@example.com"]
    rv = client.post(f"/api/institution/portal/invites/{members['invites'][0]['id']}/revoke", headers=t).json()
    assert rv["status"] == "revoked"


# ---------- portal ----------


def test_portal_analytics_assignments_and_privacy(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    t = teacher(db_session, client, admin, inst["id"])
    t2 = teacher(db_session, client, admin, inst["id"], email="t2@school.example", role="teacher")
    make_license(client, admin, inst["id"], seats=5)
    course = Course(title="Python Basics", slug="python-basics", level=EducationLevel.college, is_published=True)
    db_session.add(course)
    db_session.commit()

    student(client, name="Ayesha Rahman", class_or_year="Class 10")
    assert join(client, inst["join_code"]).status_code == 200
    logout(client)
    student(client, email="outsider@example.com", name="Outsider")  # not a member
    logout(client)

    r = client.post("/api/institution/portal/assignments", headers=t2,
                    json={"course_id": str(course.id), "due_on": str(today() - timedelta(days=1))})
    assert r.status_code == 422 and r.json()["error"]["code"] == "due_in_past"
    r = client.post("/api/institution/portal/assignments", headers=t2,
                    json={"course_id": str(course.id), "note": "Finish by the exam", "due_on": str(today() + timedelta(days=14))})
    assert r.status_code == 201, r.text
    assert r.json()["students"] == 1 and r.json()["completed"] == 0
    assert client.post("/api/institution/portal/assignments", headers=t2, json={"course_id": str(course.id)}).status_code == 409
    sid = me(db_session).id
    assert db_session.query(Notification).filter_by(user_id=sid, title="New course from Dhaka Model School").count() == 1
    db_session.add(Certificate(user_id=sid, course_id=course.id, title="Python Basics", certificate_code="C-1", issued_at=datetime.now(UTC)))
    db_session.commit()

    o = client.get("/api/institution/portal", headers=t).json()
    assert o["my_role"] == "admin" and o["students"] == 1 and o["courses_completed"] == 1 and len(o["daily_lessons"]) == 30
    assert o["assignments"][0]["completed"] == 1 and o["license"]["seats_used"] == 1 and len(o["licenses"]) == 1
    # teachers (not admins) don't see contract amounts
    assert client.get("/api/institution/portal", headers=t2).json()["licenses"] == []

    rows = client.get("/api/institution/portal/students", headers=t).json()
    assert [r["full_name"] for r in rows] == ["Ayesha Rahman"] and rows[0]["assignments_done"] == 1
    assert "email" not in rows[0]
    assert client.get(f"/api/institution/portal/students/{sid}", headers=t2).status_code == 200
    outsider = db_session.query(User).filter_by(email="outsider@example.com").one().id
    assert client.get(f"/api/institution/portal/students/{outsider}", headers=t).status_code == 404
    csv = client.get("/api/institution/portal/students.csv", headers=t)
    assert csv.status_code == 200 and "Ayesha Rahman,Class 10" in csv.text and "@" not in csv.text

    # admin-only actions
    assert client.post("/api/institution/portal/invites", headers=t2, json={"emails": "x@example.com"}).status_code == 403
    code = client.post("/api/institution/portal/join-code", headers=t).json()["join_code"]
    assert code != inst["join_code"]
    assert client.delete(f"/api/institution/portal/members/{sid}", headers=t2).status_code == 403
    assert client.delete(f"/api/institution/portal/members/{sid}", headers=t).status_code == 204
    tid = db_session.query(User).filter_by(email="teacher@school.example").one().id
    assert client.delete(f"/api/institution/portal/members/{tid}", headers=t).json()["error"]["code"] == "last_admin"

    # IccheGhuri admins can open any portal
    assert client.get("/api/institution/portal", headers=admin).status_code == 404
    assert client.get(f"/api/institution/portal?institution_id={inst['id']}", headers=admin).json()["my_role"] == "platform_admin"


def test_unverified_institution_has_no_portal(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin, status="pending")
    t = teacher(db_session, client, admin, inst["id"])
    assert client.get("/api/institution/portal", headers=t).json()["error"]["code"] == "institution_not_verified"
    assert client.get("/api/institution/me", headers=t).json()["can_manage"] is False


def test_staff_need_teacher_accounts(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    student(client)
    r = client.post(f"/api/admin/institutions/{inst['id']}/staff", headers=admin, json={"email": "ayesha@example.com"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_a_teacher_account"


# ---------- revenue & partners ----------


def test_licences_count_in_revenue(client, db_session, plans):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    start = today()
    lic = make_license(client, admin, inst["id"], seats=10, amount=24000, start=start, end=svc._plus_months(start, 12) - timedelta(days=1))
    o = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert o["institutions_active"] == 1 and o["licensed_seats"] == 10 and o["licenses_unpaid"] == 1
    assert o["institution_mrr"] == 0 and o["revenue_30d"] == 0  # nothing paid yet

    client.post(f"/api/admin/licenses/{lic['id']}/payment", headers=admin, json={"method": "test"})
    o = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert o["institution_mrr"] == 2000 and o["mrr"] == 2000 and o["student_mrr"] == 0 and o["arr"] == 24000
    assert o["revenue_30d"] == 24000 and o["institution_revenue_30d"] == 24000 and o["total_revenue"] == 24000
    assert o["arpu"] == 0 and o["licenses_unpaid"] == 0

    r = client.get(f"/api/admin/revenue/reports?period=monthly&year={today().year}", headers=admin).json()
    month = r["rows"][today().month - 1]
    assert month["gross_revenue"] == 24000 and month["institution_revenue"] == 24000 and r["totals"]["institution_revenue"] == 24000


def test_partners_and_sponsored_scholarships(client, db_session, plans):
    admin = staff(db_session)
    r = client.post("/api/admin/partners", headers=admin, json={
        "name": "Shikkha Foundation", "kind": "ngo", "status": "active", "committed_amount": 50000,
        "agreement_start": "2026-01-01", "agreement_end": "2026-12-31", "contact_email": "Hello@Shikkha.example"})
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["contact_email"] == "hello@shikkha.example" and p["scholarships"] == 0
    bad = client.post("/api/admin/partners", headers=admin, json={"name": "X Ltd", "agreement_start": "2026-02-01", "agreement_end": "2026-01-01"})
    assert bad.status_code == 422

    student(client)
    logout(client)
    g = client.post("/api/admin/scholarships", headers=admin,
                    json={"email": "ayesha@example.com", "plan_slug": "plus", "months": 3, "partner_id": p["id"]})
    assert g.status_code == 201, g.text
    assert g.json()["sponsor"] == "Shikkha Foundation" and g.json()["partner_id"] == p["id"]
    listed = client.get("/api/admin/partners", headers=admin).json()
    assert listed[0]["scholarships"] == 1 and listed[0]["scholarships_active"] == 1
    assert client.get("/api/admin/revenue/overview", headers=admin).json()["partners_active"] == 1

    u = client.patch(f"/api/admin/partners/{p['id']}", headers=admin, json={"status": "inactive", "notes": "Paused"}).json()
    assert u["status"] == "inactive" and u["notes"] == "Paused"
    assert client.delete(f"/api/admin/partners/{p['id']}", headers=admin).status_code == 204
    assert client.get("/api/admin/partners", headers=admin).json() == []


def test_institution_code_never_reads_mindcare():
    import inspect

    from app.api.routes import institutions as routes

    for mod in (svc, routes):
        src = inspect.getsource(mod)
        assert "MoodCheckin" not in src and "SupportRequest" not in src and "StudyTask" not in src
