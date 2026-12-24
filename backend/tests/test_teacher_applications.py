"""Teacher verification: who may apply, what is checked, who decides, and what the decision opens."""

from datetime import UTC, datetime, timedelta

from app.models import AuditLog, InstitutionMember, Notification, Role, TeacherApplication, User
from app.models.enums import MemberRole
from app.services.email import OUTBOX

from .conftest import last_code, register, same_institution
from .test_guest import guest
from .test_institutions import make_institution
from .test_institutions import teacher as institution_admin
from .test_phase4 import logout, staff, student
from .test_phase5 import teacher

URL, ADMIN = "/api/teacher-application", "/api/admin/teacher-applications"
FORM = {"institution": "Padma College", "position": "Lecturer, ICT", "subjects": ["Python", " python ", "ICT"], "is_adult": True,
        "work_email": "Rina@padma-college.example.com", "proof_url": "https://padma-college.example.com/staff"}
OK = {"checks": ["staff_page"], "note": "Listed on the college's staff page."}


def user(db, email="ayesha@example.com") -> User:
    db.expire_all()
    return db.query(User).filter_by(email=email).one()


def fields(r) -> set[str]:
    return {d["field"] for d in r.json()["error"]["details"]}


def queue(client, admin, status="pending") -> list[dict]:
    r = client.get(f"{ADMIN}?status={status}", headers=admin)
    assert r.status_code == 200, r.text
    return r.json()["items"]


def test_apply_confirm_the_work_email_and_get_approved(client, db_session):
    admin = staff(db_session)
    student(client)
    r = client.post(URL, json=FORM)
    assert r.status_code == 201, r.text
    a = r.json()["application"]
    assert a["status"] == "pending" and a["subjects"] == ["Python", "ICT"] and a["work_email"] == "rina@padma-college.example.com"
    assert a["work_email_verified"] is False and a["resend_after"] > 0
    assert client.post(URL, json=FORM).json()["error"]["code"] == "application_pending"
    admin_id = user(db_session, "admin@example.com").id
    assert [n.link for n in db_session.query(Notification).filter_by(user_id=admin_id)] == ["/admin/teachers"]

    code = last_code("rina@padma-college.example.com")
    wrong = "000000" if code != "000000" else "111111"
    assert client.post(f"{URL}/code", json={"code": wrong}).json()["error"]["code"] == "invalid_code"
    assert client.post(f"{URL}/code", json={"code": code}).json()["application"]["work_email_verified"] is True
    assert user(db_session).role == Role.student  # a work email alone opens nothing

    [row] = queue(client, admin)
    assert row["work_email_verified"] and not row["work_email_taken"] and row["vouched_by"] is None and row["email"] == "ayesha@example.com"
    assert client.get("/api/admin/dashboard", headers=admin).json()["queues"]["teacher_applications"] == 1
    # the job itself has to be confirmed, and what was checked has to be written down
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json={**OK, "checks": []}).status_code == 422
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json={**OK, "checks": ["work_email"]}).status_code == 422
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json={**OK, "note": " "}).status_code == 422
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json={**OK, "checks": ["vouched"]}).json()["error"]["code"] == "not_vouched"
    db_session.rollback()

    r = client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json=OK)
    assert r.status_code == 200 and r.json()["checks"] == ["work_email", "staff_page"] and r.json()["decided_by_name"]
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json=OK).json()["error"]["code"] == "already_decided"
    db_session.rollback()
    u = user(db_session)
    assert u.role == Role.teacher and u.teacher_profile.is_verified and u.teacher_profile.institution == "Padma College"
    assert client.get("/api/auth/me").status_code == 401  # the student session ended with the student account
    assert OUTBOX[-1].to == "ayesha@example.com"
    log = db_session.query(AuditLog).filter_by(action="teacher_application.approve").one()
    assert log.details["checks"] == ["work_email", "staff_page"]
    assert queue(client, admin) == [] and len(queue(client, admin, "approved")) == 1


def test_the_form_needs_something_to_check(client, db_session):
    student(client)
    bare = {k: v for k, v in FORM.items() if k not in ("work_email", "proof_url")}
    assert "at least one thing to check" in client.post(URL, json=bare).text
    for change, field in (({"work_email": "rina@gmail.com"}, "work_email"), ({"work_email": "rina@yahoo.co.uk"}, "work_email"),
                          ({"proof_url": "http://padma.example.com"}, "proof_url"), ({"eiin": "12345"}, "eiin"),
                          ({"is_adult": False}, "is_adult"), ({"subjects": []}, "subjects")):
        r = client.post(URL, json={**FORM, **change})
        assert r.status_code == 422 and field in fields(r), change
    assert client.post(URL, json={**bare, "eiin": "123456", "work_email": ""}).status_code == 201


def test_who_cannot_apply(client, db_session):
    assert client.get(URL).status_code == 401
    student(client, birth_year=datetime.now().year - 15)
    assert "under 18" in client.get(URL).json()["blocked"]
    assert client.post(URL, json=FORM).json()["error"]["code"] == "cannot_apply"
    logout(client)
    t, _ = teacher(db_session)
    assert client.get(URL, headers=t).json()["verified"] is True
    assert client.post(URL, json=FORM, headers=t).status_code == 403
    assert client.post(URL, json=FORM, headers=staff(db_session)).status_code == 403
    for role in ("student", "admin"):
        h, _ = guest(client, role)
        assert client.post(URL, json=FORM, headers=h).status_code == 403
    assert db_session.query(TeacherApplication).filter(TeacherApplication.institution == "Padma College").count() == 0


def test_a_code_locks_after_wrong_tries_and_resends_are_limited(client, db_session):
    student(client)
    client.post(URL, json=FORM)
    code = last_code("rina@padma-college.example.com")
    wrong = "000000" if code != "000000" else "111111"
    codes = [client.post(f"{URL}/code", json={"code": wrong}).json()["error"]["code"] for _ in range(5)]
    assert codes[0] == "invalid_code" and codes[-1] == "too_many_attempts"
    assert client.post(f"{URL}/code", json={"code": code}).json()["error"]["code"] == "too_many_attempts"  # the right one is too late

    sent = len(OUTBOX)
    client.post(f"{URL}/code/resend")  # too soon: no mail
    assert len(OUTBOX) == sent
    a = db_session.query(TeacherApplication).one()
    for n in range(2, 6):
        a.code_sent_at = datetime.now(UTC) - timedelta(minutes=5)
        db_session.commit()
        assert client.post(f"{URL}/code/resend").status_code == 200
        assert len(OUTBOX) == sent + n - 1
    a.code_sent_at = datetime.now(UTC) - timedelta(minutes=5)
    db_session.commit()
    assert client.post(f"{URL}/code/resend").json()["error"]["code"] == "too_many_codes"
    assert client.post(f"{URL}/code", json={"code": last_code(a.work_email)}).json()["application"]["work_email_verified"] is True


def test_send_back_withdraw_and_apply_again(client, db_session):
    admin = staff(db_session)
    student(client)
    client.post(URL, json=FORM)
    [row] = queue(client, admin)
    assert client.post(f"{ADMIN}/{row['id']}/reject", headers=admin, json={"reason": "no"}).status_code == 422
    reason = "The link opens the home page. Send the page with your name."
    assert client.post(f"{ADMIN}/{row['id']}/reject", headers=admin, json={"reason": reason}).status_code == 200
    a = client.get(URL).json()["application"]
    assert a["status"] == "rejected" and a["reason"] == reason and user(db_session).role == Role.student
    assert reason in OUTBOX[-1].text

    assert client.post(URL, json=FORM).status_code == 201
    [row] = queue(client, admin)
    assert row["earlier"] == 1
    assert client.post(f"{URL}/withdraw").json()["application"]["status"] == "withdrawn"
    assert client.post(f"{URL}/withdraw").status_code == 404
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json=OK).json()["error"]["code"] == "already_decided"
    db_session.rollback()
    for _ in range(3):
        assert client.post(URL, json=FORM).status_code == 201
        client.post(f"{URL}/withdraw")
    assert client.post(URL, json=FORM).json()["error"]["code"] == "too_many_applications"


def test_only_admins_decide_and_guests_see_only_guests(client, db_session):
    student(client)
    client.post(URL, json=FORM)
    assert client.get(ADMIN).status_code == 403
    logout(client)
    t, _ = teacher(db_session)
    assert client.get(ADMIN, headers=t).status_code == 403
    [row] = queue(client, staff(db_session))
    assert client.post(f"{ADMIN}/{row['id']}/approve", json=OK, headers=t).status_code == 403

    g, _ = guest(client, "admin")
    rows = queue(client, g)
    assert {r["full_name"] for r in rows} == {"Nadia Karim", "Mahin Reza"} and all(r["email"].endswith(".invalid") for r in rows)
    assert client.post(f"{ADMIN}/{rows[0]['id']}/approve", json=OK, headers=g).json()["error"]["code"] == "guest_read_only"


def test_an_address_another_account_uses_is_flagged(client, db_session):
    register(client, email="rina@padma-college.example.com", name="Rina Das")
    logout(client)
    student(client)
    client.post(URL, json=FORM)
    [row] = queue(client, staff(db_session))
    assert row["work_email_taken"] is True


def test_a_waiting_application_cannot_be_skipped_in_users(client, db_session):
    admin = staff(db_session)
    t, u = teacher(db_session, verified=False)
    assert client.post(URL, json=FORM, headers=t).status_code == 201
    r = client.patch(f"/api/admin/users/{u.id}", json={"teacher_verified": True}, headers=admin)
    assert r.status_code == 409 and r.json()["error"]["code"] == "application_waiting"
    db_session.rollback()
    [row] = queue(client, admin)
    client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json=OK)
    assert client.get("/api/teacher/students", headers=t).status_code == 200  # already a teacher: stays signed in


def test_changing_role_drops_a_membership_that_no_longer_fits(client, db_session):
    admin = staff(db_session)
    student(client)
    u = user(db_session)
    same_institution(db_session, (u, MemberRole.student))
    client.patch(f"/api/admin/users/{u.id}", json={"role": "teacher"}, headers=admin)
    assert db_session.query(InstitutionMember).count() == 0 and user(db_session).teacher_profile.is_verified is False


# ---------- a verified institution vouches ----------


def _invite_staff(client, db_session, email="ayesha@example.com"):
    admin = staff(db_session)
    inst = make_institution(client, admin)
    head = institution_admin(db_session, client, admin, inst["id"])
    r = client.post("/api/institution/portal/invites", headers=head, json={"emails": email, "role": "teacher"})
    assert r.status_code == 200, r.text
    return admin, inst, head, r.json()


def test_a_staff_invite_makes_a_teacher_only_with_consent(client, db_session):
    student(client)
    admin, inst, head, sent = _invite_staff(client, db_session)
    assert sent["invited"] == ["ayesha@example.com"] and "teacher account" in OUTBOX[-1].text
    [inv] = client.get("/api/institution/me").json()["invites"]
    url = f"/api/institution/invites/{inv['id']}/accept"
    assert client.post(url).json()["error"]["code"] == "confirm_teacher_account"
    assert user(db_session).role == Role.student

    r = client.post(url, json={"become_teacher": True})
    assert r.status_code == 200 and r.json()["membership"]["role"] == "teacher"
    u = user(db_session)
    assert u.role == Role.teacher and u.teacher_profile.is_verified is False
    assert client.get("/api/institution/portal").status_code == 200  # their own institution
    assert client.post("/api/teacher/courses", json={"title": "My course", "level": "college"}).status_code == 403  # not IccheGhuri's authoring

    assert client.post(URL, json=FORM).status_code == 201
    [row] = queue(client, admin)
    assert row["vouched_by"] == inst["name"]
    assert client.post(f"{ADMIN}/{row['id']}/approve", headers=admin, json={**OK, "checks": ["vouched"]}).status_code == 200


def test_a_minor_cannot_become_staff(client, db_session):
    student(client, birth_year=datetime.now().year - 15)
    _invite_staff(client, db_session)
    [inv] = client.get("/api/institution/me").json()["invites"]
    r = client.post(f"/api/institution/invites/{inv['id']}/accept", json={"become_teacher": True})
    assert r.json()["error"]["code"] == "adults_only"
    db_session.rollback()
    assert user(db_session).role == Role.student
