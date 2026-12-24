"""Business & Revenue phase 5: academies, one-off products, entitlements, final exams and certificates.

Access rule: a student may use a product when they bought it (an active entitlement for that target) or when their
effective plan (own subscription, scholarship or institution licence) is listed in `product.included_in_plans`.

Learning stays free: every lesson and the completion certificate need no product. Products add an academy's exam,
capstone and certificate, a course's Verified badge, and a teacher's scored project evaluation.
Exam scores come only from stored answer keys (services/assessment.py).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.errors import ApiError
from app.models import (
    Academy,
    Assessment,
    AssessmentResult,
    Certificate,
    Course,
    Entitlement,
    Lesson,
    Payment,
    Product,
    Project,
    ProjectChallenge,
    SubscriptionPlan,
    User,
)
from app.models.enums import AssessmentKind, AssessmentTier, CertificateKind, PaymentStatus, ProductKind, ProjectStatus, Role
from app.services import billing
from app.services.notify import notify
from app.services.passport import new_certificate_code

CAPSTONE_PASS_SCORE = 60  # teacher's rubric score out of 100
VERIFIED_PRODUCT = "verified-certificate"
EVALUATION_PRODUCT = "project-evaluation"


# ---------- access ----------


def product_by_slug(db: Session, slug: str) -> Product | None:
    return db.scalar(select(Product).where(Product.slug == slug))


def academy_product(db: Session, academy: Academy) -> Product | None:
    return db.scalar(select(Product).where(Product.academy_id == academy.id))


def entitlement(db: Session, user: User, product: Product, target: str = "") -> Entitlement | None:
    """What the student bought and can still use. A project evaluation is used up by its review, so a revised project can buy another."""
    return db.scalar(select(Entitlement).where(Entitlement.user_id == user.id, Entitlement.product_id == product.id, Entitlement.target == target,
                                               Entitlement.revoked_at.is_(None), Entitlement.used_at.is_(None)))


def plan_includes(db: Session, user: User, product: Product, plan: SubscriptionPlan | None = None) -> bool:
    """Pass the student's effective `plan` when checking several products, so it is looked up once."""
    if not product.included_in_plans or user.role != Role.student:
        return False
    plan = plan or billing.effective_plan(db, user)
    return bool(plan and plan.slug in product.included_in_plans)


def has_access(db: Session, user: User, product: Product | None, target: str = "") -> bool:
    if product is None:
        return False
    return plan_includes(db, user, product) or entitlement(db, user, product, target) is not None


def can_take_advanced(db: Session, user: User) -> bool:
    """Advanced assessments: plans whose limits say so (Student Plus and Pro). Staff can always preview them."""
    if user.role != Role.student:
        return True
    return billing.plan_allows(db, user, "advanced_assessments")


# ---------- academies ----------


def lesson_counts(db: Session, course_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    if not course_ids:
        return {}
    return dict(db.execute(select(Lesson.course_id, func.count(Lesson.id)).where(Lesson.course_id.in_(course_ids))
                           .group_by(Lesson.course_id)).all())


def academy_courses(db: Session, academy: Academy) -> list[Course]:
    """The academy's published courses, in the academy's order."""
    rows = {c.slug: c for c in db.scalars(select(Course).where(Course.slug.in_(academy.course_slugs or []),
                                                               Course.is_published.is_(True)))}
    return [rows[s] for s in academy.course_slugs or [] if s in rows]


def available_courses(db: Session, academy: Academy) -> list[Course]:
    """Courses with lessons. The rest are "Coming soon" and aren't required for the academy certificate yet."""
    courses = academy_courses(db, academy)
    counts = lesson_counts(db, [c.id for c in courses])
    return [c for c in courses if counts.get(c.id)]


def academy_exam(db: Session, academy: Academy) -> Assessment | None:
    return db.scalar(select(Assessment).where(Assessment.academy_id == academy.id, Assessment.kind == AssessmentKind.final_exam,
                                              Assessment.is_published.is_(True)))


def course_exam(db: Session, course_id: uuid.UUID) -> Assessment | None:
    return db.scalar(select(Assessment).where(Assessment.course_id == course_id, Assessment.kind == AssessmentKind.final_exam,
                                              Assessment.academy_id.is_(None), Assessment.is_published.is_(True)))


def capstone(db: Session, academy: Academy) -> ProjectChallenge | None:
    if not academy.capstone_slug:
        return None
    return db.scalar(select(ProjectChallenge).where(ProjectChallenge.slug == academy.capstone_slug, ProjectChallenge.is_published.is_(True)))


def best_capstone_project(db: Session, user: User, challenge: ProjectChallenge | None) -> Project | None:
    if not challenge:
        return None
    rows = db.scalars(select(Project).where(Project.user_id == user.id, Project.challenge_id == challenge.id)
                      .order_by(Project.updated_at.desc())).all()
    reviewed = [p for p in rows if p.status == ProjectStatus.reviewed and p.score is not None]
    return max(reviewed, key=lambda p: p.score) if reviewed else (rows[0] if rows else None)


def completion_certificates(db: Session, user: User, course_ids: list[uuid.UUID]) -> dict[uuid.UUID, Certificate]:
    if not course_ids:
        return {}
    return {c.course_id: c for c in db.scalars(select(Certificate).where(Certificate.user_id == user.id,
                                                                          Certificate.course_id.in_(course_ids)))}


def courses_done(db: Session, user: User, academy: Academy) -> bool:
    courses = available_courses(db, academy)
    certs = completion_certificates(db, user, [c.id for c in courses])
    return bool(courses) and all(c.id in certs for c in courses)


def passed(db: Session, user: User, exam: Assessment | None) -> AssessmentResult | None:
    """The best passing attempt at a final exam, if any."""
    if not exam:
        return None
    best = None
    for r in db.scalars(select(AssessmentResult).where(AssessmentResult.user_id == user.id, AssessmentResult.assessment_id == exam.id,
                                                       AssessmentResult.completed_at.is_not(None))):
        if r.max_score and 100 * r.score >= (exam.pass_percent or 0) * r.max_score and (best is None or r.score > best.score):
            best = r
    return best


def attempts_used(db: Session, user: User, exam: Assessment) -> int:
    return db.scalar(select(func.count()).select_from(AssessmentResult).where(
        AssessmentResult.user_id == user.id, AssessmentResult.assessment_id == exam.id,
        AssessmentResult.completed_at.is_not(None))) or 0


def academy_certificate(db: Session, user: User, academy: Academy) -> Certificate | None:
    return db.scalar(select(Certificate).where(Certificate.user_id == user.id, Certificate.academy_id == academy.id))


def try_issue_academy_certificate(db: Session, user: User, academy: Academy) -> Certificate | None:
    """Issued once: every available course completed, the exam passed and (when the academy has one) the capstone
    reviewed with a passing score. Called after an exam and after a capstone review."""
    if existing := academy_certificate(db, user, academy):
        return existing
    if not has_access(db, user, academy_product(db, academy)) or not courses_done(db, user, academy):
        return None
    result = passed(db, user, academy_exam(db, academy))
    if not result:
        return None
    challenge = capstone(db, academy)
    if challenge:
        project = best_capstone_project(db, user, challenge)
        if not project or project.status != ProjectStatus.reviewed or (project.score or 0) < CAPSTONE_PASS_SCORE:
            return None
    now = datetime.now(UTC)
    cert = Certificate(user_id=user.id, academy_id=academy.id, kind=CertificateKind.academy, title=f"{academy.name} Academy",
                       certificate_code=new_certificate_code(), issued_at=now, verified_at=now,
                       score_percent=round(100 * result.score / result.max_score))
    try:
        with db.begin_nested():
            db.add(cert)
    except IntegrityError:
        return academy_certificate(db, user, academy)
    notify(db, user.id, f"Academy certificate earned: {academy.name}", "It's on your Skill Passport, marked Verified.",
           kind="certificate", link="/passport")
    return cert


# ---------- exams ----------


def check_can_start(db: Session, user: User, a: Assessment) -> None:
    """Raise unless this student may start `a` now. Practice tests are free except the advanced tier."""
    if a.tier == AssessmentTier.advanced and not can_take_advanced(db, user):
        raise ApiError(403, "plan_required", "Advanced assessments come with Student Plus or Pro.")
    if a.kind != AssessmentKind.final_exam:
        return
    if a.academy_id:
        academy = db.get(Academy, a.academy_id)
        if not academy or not has_access(db, user, academy_product(db, academy)):
            raise ApiError(403, "academy_locked", "This exam is part of an academy. Unlock the academy first.")
        if not courses_done(db, user, academy):
            raise ApiError(409, "courses_incomplete", "Finish every available course in the academy before the exam.")
    elif a.course_id:
        if not has_access(db, user, product_by_slug(db, VERIFIED_PRODUCT), str(a.course_id)):
            raise ApiError(403, "verification_locked", "Buy the verified certificate for this course to take its exam.")
        if a.course_id not in completion_certificates(db, user, [a.course_id]):
            raise ApiError(409, "course_incomplete", "Finish every lesson of the course before the exam.")
    if passed(db, user, a):
        raise ApiError(409, "already_passed", "You've already passed this exam.")
    if a.max_attempts and attempts_used(db, user, a) >= a.max_attempts:
        raise ApiError(409, "no_attempts_left", "You've used every attempt for this exam.")


def after_exam(db: Session, user: User, a: Assessment) -> None:
    """A submitted final exam: verify the course certificate, or try the academy certificate."""
    if a.kind != AssessmentKind.final_exam:
        return
    db.flush()
    result = passed(db, user, a)
    if not result:
        return
    if a.academy_id:
        if academy := db.get(Academy, a.academy_id):
            try_issue_academy_certificate(db, user, academy)
    elif a.course_id and has_access(db, user, product_by_slug(db, VERIFIED_PRODUCT), str(a.course_id)):  # refunded mid-attempt: no badge
        cert = completion_certificates(db, user, [a.course_id]).get(a.course_id)
        if cert and not cert.verified_at:
            cert.verified_at = datetime.now(UTC)
            cert.score_percent = round(100 * result.score / result.max_score)
            notify(db, user.id, f"Certificate verified: {cert.title.removeprefix('Completed: ')}",
                   "Your certificate now shows the Verified badge.", kind="certificate", link="/passport")


# ---------- buying ----------


def target_for(db: Session, user: User, product: Product, target: str | None) -> str:
    """Check what a per-item product is bought for, and normalise it."""
    if product.kind == ProductKind.academy:
        academy = product.academy
        if not academy or not academy.is_published or not available_courses(db, academy):
            raise ApiError(409, "academy_coming_soon", "This academy isn't open yet.")
        return ""
    try:
        tid = uuid.UUID(target or "")
    except ValueError:
        raise ApiError(422, "target_required", "Choose what this purchase is for.") from None
    if product.kind == ProductKind.verified_certificate:
        if not course_exam(db, tid):
            raise ApiError(409, "no_exam", "This course doesn't offer a verified certificate yet.")
    elif product.kind == ProductKind.project_evaluation:
        p = db.get(Project, tid)
        if not p or p.user_id != user.id:
            raise ApiError(404, "project_not_found", "Project not found.")
        if p.status != ProjectStatus.submitted:
            raise ApiError(409, "not_submitted", "Submit the project for review before asking for an evaluation.")
    return str(tid)


def check_purchasable(db: Session, user: User, product: Product, target: str | None) -> str:
    if not product.is_active or product.price < billing.MIN_AMOUNT:
        raise ApiError(400, "product_not_purchasable", "This item can't be bought right now.")
    t = target_for(db, user, product, target)
    if has_access(db, user, product, t):
        raise ApiError(409, "already_owned", "You already have this.")
    return t


def quote(db: Session, user: User, product: Product, target: str | None, code: str | None) -> tuple[billing.Quote, str]:
    t = check_purchasable(db, user, product, target)
    return billing.apply_coupon(db, user, product.price, product.slug, product.name, None, code), t


def start_purchase(db: Session, user: User, product: Product, target: str | None, code: str | None) -> tuple[Payment, str]:
    if not get_settings().payments_enabled:
        raise ApiError(503, "payments_not_configured", "Payments are not set up yet. Please try again later.")
    billing.check_can_buy(user)
    q, t = quote(db, user, product, target, code)
    # Two open checkouts (two tabs) could both be paid for the same item. Abandoned ones stop blocking after the window.
    since = datetime.now(UTC) - billing.OPEN_CHECKOUT_WINDOW
    open_ = db.scalars(select(Payment).where(Payment.user_id == user.id, Payment.product_id == product.id, Payment.target == t,
                                             Payment.status == PaymentStatus.initiated)).all()
    if any(billing.aware(p.created_at) > since for p in open_):
        raise ApiError(409, "checkout_open", "You already have a checkout open for this. Finish it there, or try again in 30 minutes.")
    return billing.open_payment(db, user, q, Payment(product_id=product.id, target=t, currency=product.currency))


def grant(db: Session, payment: Payment) -> Entitlement:
    """Called by billing.mark_paid for a product payment. Reactivates a refunded entitlement rather than adding a row."""
    e = db.scalar(select(Entitlement).where(Entitlement.user_id == payment.user_id, Entitlement.product_id == payment.product_id,
                                            Entitlement.target == payment.target))
    now = datetime.now(UTC)
    if e:
        e.revoked_at, e.payment_id, e.granted_at, e.used_at = None, payment.id, now, None
    else:
        e = Entitlement(user_id=payment.user_id, product_id=payment.product_id, target=payment.target, payment_id=payment.id, granted_at=now)
        db.add(e)
    return e


def revoke(db: Session, payment: Payment) -> None:
    """A refund takes the access back. Certificates already earned stay: they record what the student did."""
    e = db.scalar(select(Entitlement).where(Entitlement.payment_id == payment.id, Entitlement.revoked_at.is_(None)))
    if e:
        e.revoked_at = datetime.now(UTC)


def entitlements(db: Session, user: User) -> list[Entitlement]:
    return list(db.scalars(select(Entitlement).where(Entitlement.user_id == user.id, Entitlement.revoked_at.is_(None))
                           .order_by(Entitlement.granted_at.desc())))


# ---------- paid project evaluation ----------


def paid_evaluations(db: Session, project_ids: list[uuid.UUID]) -> set[str]:
    """Project ids with an unused paid evaluation."""
    product = product_by_slug(db, EVALUATION_PRODUCT)
    if not product or not project_ids:
        return set()
    return set(db.scalars(select(Entitlement.target).where(
        Entitlement.product_id == product.id, Entitlement.target.in_([str(i) for i in project_ids]),
        Entitlement.revoked_at.is_(None), Entitlement.used_at.is_(None))))


def _open_evaluation(db: Session, project: Project) -> Entitlement | None:
    product = product_by_slug(db, EVALUATION_PRODUCT)
    return db.scalar(select(Entitlement).where(Entitlement.product_id == product.id, Entitlement.target == str(project.id),
                                               Entitlement.revoked_at.is_(None), Entitlement.used_at.is_(None))) if product else None


def check_review(db: Session, project: Project, score: int | None) -> None:
    """Before a review is saved: a paid evaluation needs a rubric score."""
    if score is None and _open_evaluation(db, project):
        raise ApiError(422, "score_required", "This is a paid evaluation: give a rubric score out of 100.",
                       details=[{"field": "score", "message": "Required for a paid evaluation"}])


def after_review(db: Session, project: Project, score: int | None) -> None:
    """A teacher reviewed a project: use up a paid evaluation and try any academy capstone."""
    if e := _open_evaluation(db, project):
        e.used_at = datetime.now(UTC)
    if project.challenge_id:
        ch = db.get(ProjectChallenge, project.challenge_id)
        owner = db.get(User, project.user_id)
        for academy in db.scalars(select(Academy).where(Academy.capstone_slug == ch.slug)) if ch and owner else []:
            db.flush()
            try_issue_academy_certificate(db, owner, academy)


def exams_for_admin(db: Session) -> list[Assessment]:
    """Final exams and advanced tests (published or draft), for the admin review page."""
    return list(db.scalars(select(Assessment).options(selectinload(Assessment.questions)).where(
        (Assessment.kind == AssessmentKind.final_exam) | (Assessment.tier == AssessmentTier.advanced)).order_by(Assessment.title)))
