"""Admin and teacher portals: numbers match the pages behind them, drafts stay private, and people hear back."""

import csv
import io
from datetime import UTC, datetime, timedelta

from app.models import (
    AuditLog, ContactMessage, Course, LearningProgress, Lesson, Notification, Project, Role, SkillRecord, StudentProfile, User,
)
from app.models.enums import EducationLevel, ProgressStatus, ProjectStatus

from .test_guest import guest
from .test_phase4 import logout, staff, student
from .test_phase5 import me, teacher


def _course(db, title="Live", published=True, author=None) -> Course:
    c = Course(title=title, slug=title.lower().replace(" ", "-"), level=EducationLevel.college, category="programming", is_published=published,
               created_by=author.id if author else None)
    c.lessons.append(Lesson(title="One", content_md="# One", order_index=0))
    db.add(c)
    db.commit()
    return c


def _busy_guest(db, course) -> User:
    """A guest student with one of everything the dashboards count."""
    u = User(email="g@guest.iccheghuri.invalid", full_name="Guest Student", role=Role.student, is_guest=True, last_login_at=datetime.now(UTC))
    u.student_profile = StudentProfile(education_level=EducationLevel.college)
    db.add(u)
    db.flush()
    db.add_all([
        LearningProgress(user_id=u.id, course_id=course.id, lesson_id=course.lessons[0].id, status=ProgressStatus.completed, percent=100,
                         completed_at=datetime.now(UTC)),
        Project(user_id=u.id, title="Guest project", status=ProjectStatus.submitted, submitted_at=datetime.now(UTC)),
        SkillRecord(user_id=u.id, kind="award", title="Guest award"),
    ])
    db.commit()
    return u


def test_dashboards_leave_guests_out_and_match_the_queues(client, db_session):
    _busy_guest(db_session, _course(db_session))
    admin = staff(db_session)
    d = client.get("/api/admin/dashboard", headers=admin).json()
    assert d["stats"]["students"] == 0 and d["stats"]["new_30d"] == 1  # the admin
    assert sum(x["count"] for x in d["signups"] + d["lessons_completed"] + d["students_by_level"]) == 0
    assert d["queues"]["achievements_pending"] == len(client.get("/api/admin/skill-records", headers=admin).json()) == 0
    assert d["queues"]["projects_submitted"] == len(client.get("/api/projects/review-queue", headers=admin).json()) == 0

    t, _ = teacher(db_session)
    s = client.get("/api/teacher/dashboard", headers=t).json()
    assert (s["stats"]["active_7d"], s["stats"]["lessons_completed_7d"], s["stats"]["review_queue"]) == (0, 0, 0)
    assert s["courses"][0]["learners"] == 0


def test_active_counts_people_who_study_without_signing_in_again(client, db_session):
    c = _course(db_session)
    student(client)
    u = me(db_session)
    u.last_login_at = datetime.now(UTC) - timedelta(days=20)
    db_session.commit()
    admin = staff(db_session)
    assert client.get("/api/admin/dashboard", headers=admin).json()["stats"]["active_7d"] == 0
    client.post("/api/learning/progress", json={"lesson_id": str(c.lessons[0].id), "status": "completed"})
    assert client.get("/api/admin/dashboard", headers=admin).json()["stats"]["active_7d"] == 1


def test_drafts_are_private_to_their_author_and_admins(client, db_session):
    t, author = teacher(db_session)
    other, _ = teacher(db_session, email="t2@example.com")
    draft = _course(db_session, "Secret draft", published=False, author=author)
    url = f"/api/teacher/courses/{draft.id}"
    assert client.get(url, headers=t).status_code == 200
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, json={"title": "Hijack"}, headers=other).status_code == 404
    assert "Secret draft" not in client.get("/api/teacher/courses", headers=other).text
    assert "Secret draft" not in client.get("/api/teacher/dashboard", headers=other).text
    admin = staff(db_session)
    assert client.get(url, headers=admin).json()["can_edit"] is True

    ha, _ = guest(client, "admin")
    assert client.get(url, headers=ha).status_code == 404 and "Secret draft" not in client.get("/api/teacher/courses", headers=ha).text
    live = _course(db_session, "Open course")
    assert client.get(f"/api/teacher/courses/{live.id}", headers=ha).json()["can_edit"] is False


def test_a_live_course_never_gets_a_blank_lesson(client, db_session):
    t, author = teacher(db_session)
    c = _course(db_session, author=author)
    url = f"/api/teacher/courses/{c.id}/lessons"
    assert client.post(url, json={"title": "Blank", "content_md": "  "}, headers=t).json()["error"]["code"] == "lesson_empty"
    db_session.rollback()
    colab = {"title": "Notebook", "colab_url": "https://colab.research.google.com/drive/x"}
    assert client.post(url, json=colab, headers=t).status_code == 201
    # section headings: set, trimmed, and cleared with a blank
    lesson = f"/api/teacher/lessons/{c.lessons[0].id}"
    assert client.patch(lesson, json={"module": "  Basics "}, headers=t).json()["lessons"][0]["module"] == "Basics"
    assert client.patch(lesson, json={"title": "Renamed"}, headers=t).json()["lessons"][0]["module"] == "Basics"
    assert client.patch(lesson, json={"module": ""}, headers=t).json()["lessons"][0]["module"] is None
    r = client.patch(lesson, json={"content_md": ""}, headers=t)
    assert r.json()["error"]["code"] == "lesson_empty"


def test_contact_messages_reach_admins(client, db_session):
    body = {"name": "Rahim", "email": "rahim@example.com", "subject": "School licence", "message": "Can our school join?"}
    assert client.post("/api/contact", json=body).status_code == 201
    admin = staff(db_session)
    assert client.get("/api/admin/dashboard", headers=admin).json()["queues"]["messages_open"] == 1
    m = client.get("/api/admin/contact-messages", headers=admin).json()[0]
    assert m["email"] == "rahim@example.com" and m["message"] == body["message"]
    for _ in range(2):  # repeating it changes nothing and isn't audited twice
        assert client.patch(f"/api/admin/contact-messages/{m['id']}", json={"handled": True}, headers=admin).json()["handled"] is True
    assert client.get("/api/admin/contact-messages", headers=admin).json() == []
    assert len(client.get("/api/admin/contact-messages?handled=true", headers=admin).json()) == 1
    assert db_session.query(AuditLog).filter(AuditLog.action.like("contact_message.%")).count() == 1

    db_session.query(ContactMessage).update({"handled": False})
    db_session.commit()
    t, _ = teacher(db_session)
    assert client.get("/api/admin/contact-messages", headers=t).status_code == 403
    ha, _ = guest(client, "admin")
    assert client.get("/api/admin/contact-messages", headers=ha).json()["error"]["code"] == "guest_hidden"
    assert client.get("/api/admin/dashboard", headers=ha).json()["queues"]["messages_open"] == 0


def test_verifying_a_teacher_tells_them(client, db_session):
    _, u = teacher(db_session, verified=False)
    admin = staff(db_session)
    assert [x["id"] for x in client.get("/api/admin/users?teacher_verified=false", headers=admin).json()["items"]] == [str(u.id)]
    for _ in range(2):
        client.patch(f"/api/admin/users/{u.id}", json={"teacher_verified": True}, headers=admin)
    assert client.get("/api/admin/users?teacher_verified=false", headers=admin).json()["total"] == 0
    assert [n.title for n in db_session.query(Notification).filter_by(user_id=u.id)] == ["Your teacher account is verified"]
    client.patch(f"/api/admin/users/{u.id}", json={"teacher_verified": False}, headers=admin)
    assert db_session.query(Notification).filter_by(user_id=u.id, title="Your teacher verification was removed").count() == 1


def test_a_support_request_alerts_admins_without_its_content(client, db_session):
    admin = staff(db_session)
    assert client.get("/api/admin/support-requests/summary", headers=admin).json() == {"open": 0, "oldest_at": None}
    student(client)
    client.post("/api/mindcare/support-requests", json={"topic": "stress", "message": "I feel overwhelmed lately"})
    n = db_session.query(Notification).join(User, User.id == Notification.user_id).filter(User.role == Role.admin).one()
    text = f"{n.title} {n.body}".lower()
    assert n.link == "/admin/support" and not any(w in text for w in ("overwhelmed", "stress", "ayesha"))
    s = client.get("/api/admin/support-requests/summary", headers=admin).json()
    assert s["open"] == 1 and s["oldest_at"]
    assert db_session.query(AuditLog).filter_by(action="support_request.view_inbox").count() == 0

    rid = client.get("/api/admin/support-requests", headers=admin).json()[0]["id"]
    assert client.patch(f"/api/admin/support-requests/{rid}", json={"status": "closed"}, headers=admin).json()["handled_at"]
    assert client.patch(f"/api/admin/support-requests/{rid}", json={"status": "open"}, headers=admin).json()["handled_at"] is None


def test_guest_accounts_cannot_be_promoted_or_reviewed_by_real_staff(client, db_session):
    g = _busy_guest(db_session, _course(db_session))
    admin = staff(db_session)
    assert client.patch(f"/api/admin/users/{g.id}", json={"role": "admin"}, headers=admin).status_code == 404
    p = db_session.query(Project).one()
    assert client.post(f"/api/projects/{p.id}/review", json={"feedback": "Nicely done, well explained"}, headers=admin).status_code == 404
    r = db_session.query(SkillRecord).one()
    assert client.post(f"/api/admin/skill-records/{r.id}/verify", json={"status": "verified", "review_note": "Checked"}, headers=admin).status_code == 404
    # Announcements count people, not throwaway accounts.
    assert client.post("/api/admin/announcements", json={"title": "Exam week", "audience": "all"}, headers=admin).json() == {"sent": 1}


def test_student_csv_does_not_run_names_as_formulas(client, db_session):
    from app.models import Institution, InstitutionMember
    from app.models.enums import InstitutionStatus, MemberRole

    student(client, name="=HYPERLINK(1)")
    logout(client)
    inst = Institution(name="Test College", kind="college", status=InstitutionStatus.verified, join_code="ABC123")
    db_session.add(inst)
    db_session.flush()
    db_session.add(InstitutionMember(institution_id=inst.id, user_id=me(db_session).id, role=MemberRole.student))
    db_session.commit()
    r = client.get(f"/api/institution/portal/students.csv?institution_id={inst.id}", headers=staff(db_session))
    assert r.status_code == 200, r.text
    assert list(csv.reader(io.StringIO(r.text)))[1][0] == "'=HYPERLINK(1)"
