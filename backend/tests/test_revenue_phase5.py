"""Business & Revenue phase 5: academies, one-off products, entitlements, final exams and verified certificates."""

import contextlib
import io
import re
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError

from app.models import (
    Academy,
    CouponRedemption,
    Assessment,
    Certificate,
    Course,
    Entitlement,
    LearningProgress,
    Payment,
    Project,
    ProjectChallenge,
    User,
)
from app.models.enums import AssessmentKind, AssessmentTier, PaymentProvider, ProgressStatus, ProjectStatus, Role
from app.seed_academies import seed_academies
from app.seed_challenges import seed_challenges
from app.seed_exams import EXAMS, seed_exams
from app.seed_full_courses import seed_catalog, seed_full_courses
from app.seed_plans import seed_plans
from app.services.passport import issue_certificate_if_complete

from .test_billing import buy, me
from .test_billing_phase2 import coupon
from .test_phase4 import logout, staff, student


@pytest.fixture()
def world(db_session):
    seed_plans(db_session)
    seed_full_courses(db_session)
    seed_catalog(db_session)
    seed_challenges(db_session)
    seed_academies(db_session)
    seed_exams(db_session)


def academy(db, slug) -> Academy:
    return db.query(Academy).filter_by(slug=slug).one()


def exam_for(db, *, academy_slug=None, course_slug=None) -> Assessment:
    q = db.query(Assessment).filter(Assessment.kind == AssessmentKind.final_exam)
    if academy_slug:
        return q.filter(Assessment.academy_id == academy(db, academy_slug).id).one()
    return q.filter(Assessment.course_id == db.query(Course).filter_by(slug=course_slug).one().id).one()


def publish(db, exam: Assessment) -> Assessment:
    exam.is_published = True
    db.commit()
    return exam


def complete(db, user: User, *slugs: str) -> None:
    for slug in slugs:
        course = db.query(Course).filter_by(slug=slug).one()
        for lesson in course.lessons:
            db.add(LearningProgress(user_id=user.id, course_id=course.id, lesson_id=lesson.id, status=ProgressStatus.completed,
                                    percent=100, completed_at=datetime.now(UTC)))
        issue_certificate_if_complete(db, user.id, course)
    db.commit()


def available_slugs(db, slug: str) -> list[str]:
    a = academy(db, slug)
    return [c.slug for c in db.query(Course).filter(Course.slug.in_(a.course_slugs)) if c.lessons]


def take(client, exam: Assessment, correct: bool = True):
    start = client.post(f"/api/assessments/{exam.id}/start")
    assert start.status_code == 200, start.text
    assert all("correct_option" not in q for q in start.json()["questions"])  # keys never reach students
    answers = {str(q.id): (q.correct_option if correct else (q.correct_option + 1) % len(q.options)) for q in exam.questions}
    r = client.post(f"/api/assessments/attempts/{start.json()['attempt_id']}/submit", json={"answers": answers})
    assert r.status_code == 200, r.text
    return r.json()


def purchase(client, product, target=None, outcome="paid"):
    r = client.post("/api/purchases", json={"product_slug": product, "target": target})
    assert r.status_code == 201, r.text
    tran = r.json()["tran_id"]
    done = client.post(f"/api/payments/{tran}/test-complete", json={"outcome": outcome})
    assert done.status_code == 200, done.text
    return done.json()


# ---------- catalogue ----------


def test_academies_open_only_with_real_courses_and_carry_unesco_levels(client, db_session, world):
    student(client)
    cards = {c["slug"]: c for c in client.get("/api/academies").json()}
    assert set(cards) == {"python", "ai-ml", "data-science", "career", "web-development"}
    assert not any(c["coming_soon"] for c in cards.values())
    assert cards["web-development"]["course_count"] == 3 and cards["data-science"]["course_count"] == 5
    assert cards["ai-ml"]["competencies"] == ["understand", "apply", "create"]
    assert cards["python"]["access"]["product"]["price"] == 999 and not cards["python"]["access"]["has_access"]

    # An academy whose courses have no lessons yet can't be sold.
    academy(db_session, "web-development").course_slugs = ["robotics-iot-school"]
    course = db_session.scalar(select(Course).where(Course.slug == "robotics-iot-school"))
    course.lessons.clear()
    db_session.commit()
    cards = {c["slug"]: c for c in client.get("/api/academies").json()}
    assert cards["web-development"]["coming_soon"]
    r = client.post("/api/purchases", json={"product_slug": "academy-web-development"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "academy_coming_soon"

    detail = client.get("/api/academies/python").json()
    assert detail["exam"] is None  # drafts stay hidden until an admin publishes them
    assert detail["capstone"]["slug"] == "python-quiz-game" and detail["courses"][0]["competency"] == "understand"
    # Lessons stay free: the course itself has no lock.
    assert all(not c.get("locked") for c in detail["courses"])


def test_final_exams_are_drafts_and_hidden_from_the_practice_list(client, db_session, world):
    assert db_session.query(Assessment).filter_by(kind=AssessmentKind.final_exam).count() == len(EXAMS)
    assert not db_session.query(Assessment).filter_by(kind=AssessmentKind.final_exam, is_published=True).count()
    publish(db_session, exam_for(db_session, academy_slug="python"))
    student(client)
    titles = [a["title"] for a in client.get("/api/assessments").json()]
    assert not any("final exam" in t or "Verified exam" in t for t in titles)


def test_every_academy_has_real_courses_a_capstone_and_an_exam(db_session, world):
    for a in db_session.query(Academy).all():
        assert sorted(available_slugs(db_session, a.slug)) == sorted(a.course_slugs), a.slug
        assert db_session.query(ProjectChallenge).filter_by(slug=a.capstone_slug, is_published=True).count() == 1, a.slug
        assert len(exam_for(db_session, academy_slug=a.slug).questions) == 10, a.slug


# ---------- academy journey ----------


def test_academy_purchase_exam_capstone_and_certificate(client, db_session, world):
    exam = publish(db_session, exam_for(db_session, academy_slug="python"))
    student(client)
    u = me(db_session)

    r = client.post(f"/api/assessments/{exam.id}/start")
    assert r.status_code == 403 and r.json()["error"]["code"] == "academy_locked"

    pay = purchase(client, "academy-python")
    assert pay["plan_name"] == "Python Programming Academy" and pay["billing_cycle"] is None and pay["invoice_id"]
    assert client.get(f"/api/billing/invoices/{pay['invoice_id']}").json()["plan_name"] == "Python Programming Academy"
    detail = client.get("/api/academies/python").json()
    assert detail["access"]["owned"] and detail["exam"]["can_start"] is False
    r = client.post(f"/api/assessments/{exam.id}/start")
    assert r.status_code == 409 and r.json()["error"]["code"] == "courses_incomplete"

    complete(db_session, u, *available_slugs(db_session, "python"))
    failed = take(client, exam, correct=False)
    assert failed["is_final_exam"] and failed["passed"] is False and failed["review"] == []  # no answer review on exams
    passed = take(client, exam)
    assert passed["passed"] is True and passed["percent"] == 100
    assert client.post(f"/api/assessments/{exam.id}/start").json()["error"]["code"] == "already_passed"
    # The capstone isn't done yet, so no academy certificate.
    assert not db_session.query(Certificate).filter_by(user_id=u.id, academy_id=academy(db_session, "python").id).count()

    challenge = db_session.query(ProjectChallenge).filter_by(slug="python-quiz-game").one()
    project = Project(user_id=u.id, title="Quiz", challenge_id=challenge.id, status=ProjectStatus.submitted,
                      submitted_at=datetime.now(UTC), documentation="x" * 120)
    db_session.add(project)
    db_session.commit()
    teacher = staff(db_session, role=Role.teacher, email="t@example.com")
    r = client.post(f"/api/projects/{project.id}/review", json={"feedback": "Good structure, add tests.", "score": 80}, headers=teacher)
    assert r.status_code == 200, r.text

    cert = db_session.query(Certificate).filter_by(user_id=u.id, academy_id=academy(db_session, "python").id).one()
    assert cert.kind.value == "academy" and cert.verified_at and cert.score_percent == 100
    check = client.get(f"/api/public/certificates/{cert.certificate_code}").json()
    assert check["valid"] and check["verified"] and check["kind"] == "academy"
    passport = client.get("/api/skills/passport").json()
    assert passport["academies"][0]["certificate_code"] == cert.certificate_code


def test_attempt_limit(client, db_session, world):
    exam = publish(db_session, exam_for(db_session, academy_slug="python"))
    exam.max_attempts = 1
    db_session.commit()
    student(client)
    purchase(client, "academy-python")
    complete(db_session, me(db_session), *available_slugs(db_session, "python"))
    take(client, exam, correct=False)
    r = client.post(f"/api/assessments/{exam.id}/start")
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_attempts_left"


def test_pro_plan_includes_academies_and_blocks_double_buying(client, db_session, world):
    student(client)
    buy(client, "pro")
    access = client.get("/api/academies/ai-ml").json()["access"]
    assert access["via_plan"] and access["has_access"] and not access["owned"]
    r = client.post("/api/purchases", json={"product_slug": "academy-ai-ml"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_owned"


def test_second_open_checkout_for_the_same_item_is_refused(client, db_session, world):
    student(client)
    first = client.post("/api/purchases", json={"product_slug": "academy-career"})
    assert first.status_code == 201, first.text
    r = client.post("/api/purchases", json={"product_slug": "academy-career"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "checkout_open"
    assert client.post("/api/purchases", json={"product_slug": "academy-python"}).status_code == 201  # other items are fine
    # An abandoned checkout stops blocking once it is older than the window.
    p = db_session.query(Payment).filter_by(tran_id=first.json()["tran_id"]).one()
    p.created_at = datetime(2020, 1, 1, tzinfo=UTC)
    db_session.commit()
    assert client.post("/api/purchases", json={"product_slug": "academy-career"}).status_code == 201


def test_coupons_on_products(client, db_session, world):
    admin = staff(db_session)
    coupon(client, admin)  # SAVE20, any item
    coupon(client, admin, code="PROONLY", plan_slugs=["pro"])
    coupon(client, admin, code="YEARLY", cycles=["yearly"], kind="fixed", value=100)
    coupon(client, admin, code="ACADEMY", plan_slugs=["academy-career"], kind="fixed", value=300)
    student(client)
    for code in ("PROONLY", "YEARLY"):  # limited to a plan or a billing cycle: never fits a one-off product
        r = client.post("/api/purchases/quote", json={"product_slug": "academy-career", "coupon_code": code})
        assert r.status_code == 400 and r.json()["error"]["code"] == "coupon_invalid", code
    q = client.post("/api/purchases/quote", json={"product_slug": "academy-career", "coupon_code": "academy"}).json()
    assert (q["list_amount"], q["discount_amount"], q["amount"], q["coupon_code"]) == (999, 300, 699, "ACADEMY")
    q = client.post("/api/purchases/quote", json={"product_slug": "academy-career", "coupon_code": "save20"}).json()
    assert q["discount_amount"] > 0 and q["amount"] == 999 - q["discount_amount"]

    r = client.post("/api/purchases", json={"product_slug": "academy-career", "coupon_code": "academy"})
    assert r.status_code == 201, r.text
    done = client.post(f"/api/payments/{r.json()['tran_id']}/test-complete", json={"outcome": "paid"}).json()
    assert (done["amount"], done["list_amount"], done["discount_amount"], done["coupon_code"]) == (699, 999, 300, "ACADEMY")
    assert db_session.query(CouponRedemption).filter_by(payment_id=uuid.UUID(done["id"])).one().discount_amount == 300
    assert client.get("/api/academies/career").json()["access"]["owned"]


def test_refund_takes_access_back(client, db_session, world):
    student(client)
    pay = purchase(client, "academy-career")
    assert client.get("/api/academies/career").json()["access"]["owned"]
    assert len(client.get("/api/me/entitlements").json()) == 1
    admin = staff(db_session)
    r = client.post(f"/api/admin/payments/{pay['id']}/refund", json={"reason": "Bought by mistake"}, headers=admin)
    assert r.status_code == 200, r.text
    assert not client.get("/api/academies/career").json()["access"]["has_access"]
    assert client.get("/api/me/entitlements").json() == []
    # Buying again reactivates the same entitlement row.
    purchase(client, "academy-career")
    assert db_session.query(Entitlement).count() == 1


def test_minor_needs_guardian_consent_for_products(client, db_session, world):
    student(client, birth_year=datetime.now().year - 14)
    profile = me(db_session).student_profile
    profile.guardian_consent_at = None
    db_session.commit()
    r = client.post("/api/purchases", json={"product_slug": "academy-python"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "guardian_consent_required"


# ---------- verified certificates ----------


def test_verified_certificate_flow(client, db_session, world):
    course = db_session.query(Course).filter_by(slug="python-oop-college").one()
    student(client)
    r = client.post("/api/purchases", json={"product_slug": "verified-certificate", "target": str(course.id)})
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_exam"  # draft exam: not on sale yet

    exam = publish(db_session, exam_for(db_session, course_slug="python-oop-college"))
    v = client.get(f"/api/courses/{course.id}/verification").json()
    assert v["available"] and not v["access"]["has_access"] and not v["course_completed"]
    assert client.post(f"/api/assessments/{exam.id}/start").json()["error"]["code"] == "verification_locked"

    purchase(client, "verified-certificate", str(course.id))
    assert client.post(f"/api/assessments/{exam.id}/start").json()["error"]["code"] == "course_incomplete"
    u = me(db_session)
    complete(db_session, u, "python-oop-college")
    take(client, exam)

    v = client.get(f"/api/courses/{course.id}/verification").json()
    assert v["verified"] and v["score_percent"] == 100
    check = client.get(f"/api/public/certificates/{v['certificate_code']}").json()
    assert check["verified"] and check["kind"] == "completion"
    assert next(c for c in client.get("/api/skills/passport").json()["courses"] if c["course_id"] == str(course.id))["verified"]

    # The purchase is per course: another course isn't covered.
    other = db_session.query(Course).filter_by(slug="ai-ml-basics-school").one()
    publish(db_session, exam_for(db_session, course_slug="ai-ml-basics-school"))
    assert not client.get(f"/api/courses/{other.id}/verification").json()["access"]["has_access"]


def test_refund_during_an_exam_gives_no_verified_badge(client, db_session, world):
    course = db_session.query(Course).filter_by(slug="python-oop-college").one()
    exam = publish(db_session, exam_for(db_session, course_slug="python-oop-college"))
    student(client)
    pay = purchase(client, "verified-certificate", str(course.id))
    complete(db_session, me(db_session), "python-oop-college")
    start = client.post(f"/api/assessments/{exam.id}/start").json()
    r = client.post(f"/api/admin/payments/{pay['id']}/refund", json={"reason": "Changed mind"}, headers=staff(db_session))
    assert r.status_code == 200, r.text
    answers = {str(q.id): q.correct_option for q in exam.questions}
    assert client.post(f"/api/assessments/attempts/{start['attempt_id']}/submit", json={"answers": answers}).status_code == 200
    assert not client.get(f"/api/courses/{course.id}/verification").json()["verified"]


# ---------- advanced tier ----------


def test_advanced_assessments_need_plus(client, db_session, world):
    a = db_session.query(Assessment).filter_by(kind=AssessmentKind.practice).first()
    if a is None:
        from app.seed_assessments import seed_assessments

        seed_assessments(db_session)
        a = db_session.query(Assessment).filter_by(kind=AssessmentKind.practice).first()
    a.tier = AssessmentTier.advanced
    db_session.commit()
    student(client)
    card = next(c for c in client.get("/api/assessments").json() if c["id"] == str(a.id))
    assert card["tier"] == "advanced" and card["locked"]
    r = client.post(f"/api/assessments/{a.id}/start")
    assert r.status_code == 403 and r.json()["error"]["code"] == "plan_required"
    buy(client, "plus")
    assert client.post(f"/api/assessments/{a.id}/start").status_code == 200


# ---------- paid project evaluation ----------


def test_paid_evaluation_goes_first_and_needs_a_score(client, db_session, world):
    student(client)
    u = me(db_session)
    early = Project(user_id=u.id, title="Early", status=ProjectStatus.submitted, submitted_at=datetime(2026, 1, 1, tzinfo=UTC))
    paid = Project(user_id=u.id, title="Paid", status=ProjectStatus.submitted, submitted_at=datetime.now(UTC))
    paid_id = paid.id = uuid.uuid4()
    draft = Project(user_id=u.id, title="Draft", status=ProjectStatus.draft)
    db_session.add_all([early, paid, draft])
    db_session.commit()
    r = client.post("/api/purchases", json={"product_slug": "project-evaluation", "target": str(draft.id)})
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_submitted"
    purchase(client, "project-evaluation", str(paid.id))
    r = client.delete(f"/api/projects/{paid.id}")  # it would throw away what the student paid for
    assert r.status_code == 409 and r.json()["error"]["code"] == "evaluation_pending"

    teacher = staff(db_session, role=Role.teacher, email="t@example.com")
    queue = client.get("/api/projects/review-queue", headers=teacher).json()
    assert [p["title"] for p in queue] == ["Paid", "Early"] and queue[0]["paid_evaluation"]
    r = client.post(f"/api/projects/{paid.id}/review", json={"feedback": "Nice work overall."}, headers=teacher)
    assert r.status_code == 422 and r.json()["error"]["code"] == "score_required"
    assert client.post(f"/api/projects/{paid.id}/review", json={"feedback": "Nice work overall.", "score": 72},
                       headers=teacher).status_code == 200
    assert db_session.query(Entitlement).one().used_at is not None

    # Used up: a revised project can book another one.
    doc = "A longer write-up that explains what changed after the review. " * 5
    assert client.patch(f"/api/projects/{paid_id}", json={"documentation": doc, "repo_url": "https://github.com/a/b"}).status_code == 200
    assert client.post(f"/api/projects/{paid_id}/submit").status_code == 200
    purchase(client, "project-evaluation", str(paid_id))
    assert client.get(f"/api/projects/{paid_id}").json()["paid_evaluation"]
    r = client.post("/api/purchases", json={"product_slug": "project-evaluation", "target": str(paid_id)})
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_owned"
    assert client.post(f"/api/projects/{paid_id}/review", json={"feedback": "Much better now.", "score": 90}, headers=teacher).status_code == 200
    assert client.delete(f"/api/projects/{paid_id}").status_code == 204  # reviewed: free to delete


def test_review_queue_and_project_list_read_the_same_number_of_times_however_long(client, db_session, world):
    student(client)
    uid = me(db_session).id
    challenges = list(db_session.scalars(select(ProjectChallenge.id).limit(4)))
    teacher = staff(db_session, role=Role.teacher, email="t@example.com")

    def reads(path, **kw):
        db_session.expunge_all()  # a real request starts with an empty session
        seen = []
        listener = lambda *a: seen.append(a[2])  # noqa: E731
        event.listen(db_session.get_bind(), "before_cursor_execute", listener)
        try:
            rows = client.get(path, **kw)
        finally:
            event.remove(db_session.get_bind(), "before_cursor_execute", listener)
        assert rows.status_code == 200
        return len(rows.json()), len(seen)

    def add(challenge_id):
        db_session.add(Project(user_id=uid, title="P", status=ProjectStatus.submitted, submitted_at=datetime.now(UTC), challenge_id=challenge_id))
        db_session.commit()

    add(challenges[0])
    one = reads("/api/projects/review-queue", headers=teacher), reads("/api/projects")
    for c in challenges[1:]:
        add(c)
    four = reads("/api/projects/review-queue", headers=teacher), reads("/api/projects")
    assert [n for n, _ in one] == [1, 1] and [n for n, _ in four] == [4, 4]
    assert [q for _, q in one] == [q for _, q in four]


# ---------- revenue ----------


def test_one_off_sales_count_in_revenue_not_mrr(client, db_session, world):
    student(client)
    purchase(client, "academy-python")
    admin = staff(db_session)
    overview = client.get("/api/admin/revenue/overview", headers=admin).json()
    assert overview["mrr"] == 0 and overview["one_off_revenue_30d"] == 999 and overview["revenue_30d"] == 999
    year = datetime.now().year
    report = client.get(f"/api/admin/revenue/reports?period=annual&year={year}", headers=admin).json()
    assert report["totals"]["one_off_revenue"] == 999 and report["totals"]["gross_revenue"] == 999
    from app.services.forecast import load_book

    assert load_book(db_session).payments == []  # the forecast and MRR movement ignore one-off sales


def test_payment_has_exactly_one_of_plan_or_product(db_session, world):
    u = User(email="x@example.com", full_name="X", role=Role.student)
    db_session.add(u)
    db_session.commit()
    db_session.add(Payment(user_id=u.id, amount=100, provider=PaymentProvider.test, tran_id="IGX1"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------- admin review ----------


def test_admin_exam_review_shows_keys_and_guards_publishing(client, db_session, world):
    admin = staff(db_session)
    exams = client.get("/api/admin/exams", headers=admin).json()
    assert len(exams) == len(EXAMS) and all("correct_option" in q for e in exams for q in e["questions"])
    ex = exams[0]
    q = ex["questions"][0]
    r = client.patch(f"/api/admin/exam-questions/{q['id']}", json={"correct_option": 5}, headers=admin)
    assert r.status_code == 422
    r = client.patch(f"/api/admin/exam-questions/{q['id']}", json={"explanation": "Checked by a teacher."}, headers=admin)
    assert r.status_code == 200
    r = client.patch(f"/api/admin/exams/{ex['id']}", json={"is_published": True}, headers=admin)
    assert r.status_code == 200 and r.json()["is_published"]
    r = client.patch(f"/api/admin/exams/{ex['id']}", json={"pass_percent": None}, headers=admin)  # any score would pass
    assert r.status_code == 409 and r.json()["error"]["code"] == "pass_mark_required"
    r = client.patch(f"/api/admin/exam-questions/{q['id']}", json={"options": None, "correct_option": None}, headers=admin)
    assert r.status_code == 200 and r.json()["questions"][0]["options"] == q["options"]

    products = client.get("/api/admin/products", headers=admin).json()
    p = next(p for p in products if p["slug"] == "verified-certificate")
    r = client.patch(f"/api/admin/products/{p['id']}", json={"price": 5}, headers=admin)
    assert r.status_code == 422  # below the gateway minimum
    assert client.patch(f"/api/admin/products/{p['id']}", json={"price": 349}, headers=admin).json()["price"] == 349
    r = client.patch(f"/api/admin/products/{p['id']}", json={"price": None, "name": None}, headers=admin)
    assert r.status_code == 200 and r.json()["price"] == 349
    logout(client)
    student(client, email="s2@example.com")
    assert client.get("/api/admin/exams").status_code == 403


def test_code_output_answers_are_right():
    """Every "What does this print?" question in the exam drafts is checked by running its code."""
    checked = 0
    for e in EXAMS:
        for prompt, options, correct, *_ in e["questions"]:
            m = re.search(r"```python\n(.*?)```", prompt, re.S)
            if not m or "print" not in prompt.split("```")[0]:
                continue
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(m.group(1), {})  # noqa: S102 - our own seed text
            assert out.getvalue().strip() == options[correct].strip(), prompt
            checked += 1
    assert checked >= 5
