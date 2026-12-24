"""Business & Revenue phase 5: learning academies, one-off purchases, verified certificates and their admin pages.

Every lesson stays free; these routes sell structure and proof on top (see services/commerce.py).
Access is checked on the server for every exam start (routes/assessments.py -> commerce.check_can_start).
"""

import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import AdminUser, CurrentUser, DbSession, StudentUser
from app.core.errors import ApiError
from app.core.rate_limit import client_ip, rate_limit
from app.db.base import patch_fields
from app.models import Academy, Assessment, AssessmentQuestion, AuditLog, Course, Product, Project, SubscriptionPlan, User
from app.models.enums import AssessmentKind
from app.schemas.commerce import (
    AcademyCard,
    AcademyDetail,
    Access,
    AdminExam,
    AdminQuestion,
    CapstoneInfo,
    EntitlementOut,
    ExamInfo,
    ExamUpdate,
    ProductOut,
    ProductUpdate,
    PurchaseIn,
    PurchaseOut,
    PurchaseQuoteOut,
    QuestionUpdate,
    VerificationOut,
)
from app.services import billing, commerce
from app.services.billing import aware
from app.services.learning import course_card, lesson_counts, load_progress

router = APIRouter(tags=["academies"])
admin_router = APIRouter(prefix="/admin", tags=["admin-academies"])

MIN_EXAM_QUESTIONS = 5


# ---------- shapes ----------


def product_out(p: Product) -> ProductOut:
    return ProductOut(id=str(p.id), slug=p.slug, kind=p.kind, name=p.name, description=p.description, price=p.price,
                      currency=p.currency, included_in_plans=list(p.included_in_plans or []), is_active=p.is_active)


def access_out(db, user: User, product: Product | None, target: str = "", plan: SubscriptionPlan | None = None) -> Access:
    if not product:
        return Access(product=None, owned=False, via_plan=False, has_access=False)
    owned = commerce.entitlement(db, user, product, target) is not None
    via_plan = commerce.plan_includes(db, user, product, plan)
    return Access(product=product_out(product), owned=owned, via_plan=via_plan, has_access=owned or via_plan)


def exam_out(db, user: User, a: Assessment) -> ExamInfo:
    from app.models import AssessmentResult

    done = db.scalars(select(AssessmentResult).where(AssessmentResult.user_id == user.id, AssessmentResult.assessment_id == a.id,
                                                     AssessmentResult.completed_at.is_not(None))).all()
    best = max((round(100 * r.score / r.max_score) for r in done if r.max_score), default=None)
    try:
        commerce.check_can_start(db, user, a)
        reason = None
    except ApiError as e:
        reason = e.message
    passed = commerce.passed(db, user, a) is not None
    return ExamInfo(id=str(a.id), title=a.title, question_count=len(a.questions), time_limit_min=a.time_limit_min,
                    pass_percent=a.pass_percent, max_attempts=a.max_attempts, attempts_used=len(done), passed=passed,
                    best_percent=best, can_start=reason is None, blocked_reason=None if passed else reason)


def academy_card(db, user: User, a: Academy, counts: dict, plan: SubscriptionPlan | None, detail: bool = False) -> AcademyCard | AcademyDetail:
    courses = commerce.academy_courses(db, a)
    available = [c for c in courses if counts.get(c.id)]
    certs = commerce.completion_certificates(db, user, [c.id for c in available])
    cert = commerce.academy_certificate(db, user, a)
    levels = [c.competency.value for c in courses if c.competency]
    data = dict(
        slug=a.slug, name=a.name, summary=a.summary, competencies=list(dict.fromkeys(levels)), course_count=len(courses),
        available_count=len(available), coming_soon=not available,
        percent=round(100 * len(certs) / len(available)) if available else 0,
        access=access_out(db, user, commerce.academy_product(db, a), plan=plan), certificate_code=cert.certificate_code if cert else None,
    )
    if not detail:
        return AcademyCard(**data)
    progress = load_progress(db, user.id)
    exam = commerce.academy_exam(db, a)
    challenge = commerce.capstone(db, a)
    capstone = None
    if challenge:
        p = commerce.best_capstone_project(db, user, challenge)
        capstone = CapstoneInfo(
            challenge_id=str(challenge.id), slug=challenge.slug, title=challenge.title, summary=challenge.summary,
            project_id=str(p.id) if p else None, project_status=p.status.value if p else None, score=p.score if p else None,
            pass_score=commerce.CAPSTONE_PASS_SCORE,
            passed=bool(p and p.status.value == "reviewed" and (p.score or 0) >= commerce.CAPSTONE_PASS_SCORE),
        )
    return AcademyDetail(**data, description=a.description, courses=[course_card(c, counts, progress) for c in courses],
                         exam=exam_out(db, user, exam) if exam else None, capstone=capstone,
                         courses_done=bool(available) and len(certs) == len(available))


def _academy(db, slug: str) -> Academy:
    a = db.scalar(select(Academy).where(Academy.slug == slug, Academy.is_published.is_(True)))
    if not a:
        raise ApiError(404, "academy_not_found", "Academy not found.")
    return a


def _product(db, slug: str) -> Product:
    p = commerce.product_by_slug(db, slug)
    if not p:
        raise ApiError(404, "product_not_found", "That item doesn't exist.")
    return p


# ---------- student ----------


@router.get("/academies", response_model=list[AcademyCard])
def list_academies(user: CurrentUser, db: DbSession):
    rows = db.scalars(select(Academy).where(Academy.is_published.is_(True)).order_by(Academy.order_index)).all()
    counts, plan = lesson_counts(db), billing.effective_plan(db, user)
    cards = [academy_card(db, user, a, counts, plan) for a in rows]
    return sorted(cards, key=lambda c: c.coming_soon)  # open academies first, stable within each group


@router.get("/academies/{slug}", response_model=AcademyDetail)
def get_academy(slug: str, user: CurrentUser, db: DbSession):
    return academy_card(db, user, _academy(db, slug), lesson_counts(db), billing.effective_plan(db, user), detail=True)


@router.get("/products", response_model=list[ProductOut])
def list_products(db: DbSession):
    return [product_out(p) for p in db.scalars(select(Product).where(Product.is_active.is_(True)).order_by(Product.price))]


@router.post("/purchases/quote", response_model=PurchaseQuoteOut, dependencies=[Depends(rate_limit("coupon", 20, 60))])
def purchase_quote(body: PurchaseIn, user: StudentUser, db: DbSession):
    product = _product(db, body.product_slug)
    q, _ = commerce.quote(db, user, product, body.target, body.coupon_code)
    return PurchaseQuoteOut(product_slug=product.slug, list_amount=q.list_amount, discount_amount=q.discount, amount=q.amount,
                            coupon_code=q.coupon.code if q.coupon else None, coupon_description=q.coupon.description if q.coupon else None)


@router.post("/purchases", response_model=PurchaseOut, status_code=201, dependencies=[Depends(rate_limit("checkout", 10, 60))])
def purchase(body: PurchaseIn, user: StudentUser, db: DbSession):
    payment, url = commerce.start_purchase(db, user, _product(db, body.product_slug), body.target, body.coupon_code)
    return PurchaseOut(tran_id=payment.tran_id, checkout_url=url, provider=payment.provider)


@router.get("/me/entitlements", response_model=list[EntitlementOut])
def my_entitlements(user: StudentUser, db: DbSession):
    out = []
    for e in commerce.entitlements(db, user):
        title = None
        if e.target:
            tid = uuid.UUID(e.target)
            obj = db.get(Course, tid) or db.get(Project, tid)
            title = obj.title if obj else None
        elif e.product.academy:
            title = e.product.academy.name
        out.append(EntitlementOut(id=str(e.id), product=product_out(e.product), target=e.target, target_title=title,
                                  granted_at=aware(e.granted_at), used_at=aware(e.used_at)))
    return out


@router.get("/courses/{course_id}/verification", response_model=VerificationOut)
def course_verification(course_id: uuid.UUID, user: CurrentUser, db: DbSession):
    course = db.get(Course, course_id)
    if not course or not course.is_published:
        raise ApiError(404, "course_not_found", "Course not found.")
    exam = commerce.course_exam(db, course.id)
    cert = commerce.completion_certificates(db, user, [course.id]).get(course.id)
    return VerificationOut(
        course_id=str(course.id), available=exam is not None,
        access=access_out(db, user, commerce.product_by_slug(db, commerce.VERIFIED_PRODUCT), str(course.id)),
        course_completed=cert is not None, verified=bool(cert and cert.verified_at),
        certificate_code=cert.certificate_code if cert else None, score_percent=cert.score_percent if cert else None,
        exam=exam_out(db, user, exam) if exam else None,
    )


# ---------- admin: products ----------


@admin_router.get("/products", response_model=list[ProductOut])
def admin_products(admin: AdminUser, db: DbSession):
    return [product_out(p) for p in db.scalars(select(Product).order_by(Product.kind, Product.name))]


@admin_router.patch("/products/{product_id}", response_model=ProductOut)
def admin_update_product(product_id: uuid.UUID, body: ProductUpdate, request: Request, admin: AdminUser, db: DbSession):
    p = db.get(Product, product_id)
    if not p:
        raise ApiError(404, "product_not_found", "Product not found.")
    changes = patch_fields(body, Product)
    for k, v in changes.items():
        setattr(p, k, v)
    db.add(AuditLog(actor_id=admin.id, action="product.update", target_type="product", target_id=str(p.id),
                    details={"slug": p.slug, "changed": sorted(changes)}, ip=client_ip(request)))
    db.commit()
    return product_out(p)


# ---------- admin: exam review (answer keys are visible here only) ----------


def admin_exam_out(db, a: Assessment) -> AdminExam:
    academy = db.get(Academy, a.academy_id) if a.academy_id else None
    course = db.get(Course, a.course_id) if a.course_id else None
    return AdminExam(
        id=str(a.id), title=a.title, topic=a.topic, kind=a.kind.value, tier=a.tier.value, academy_name=academy.name if academy else None,
        course_title=course.title if course else None, is_published=a.is_published, time_limit_min=a.time_limit_min,
        pass_percent=a.pass_percent, max_attempts=a.max_attempts,
        questions=[AdminQuestion(id=str(q.id), prompt=q.prompt, options=list(q.options), correct_option=q.correct_option,
                                 explanation=q.explanation, topic_tag=q.topic_tag) for q in a.questions],
    )


def _exam(db, exam_id: uuid.UUID) -> Assessment:
    a = db.scalar(select(Assessment).options(selectinload(Assessment.questions)).where(Assessment.id == exam_id))
    if not a or a not in commerce.exams_for_admin(db):
        raise ApiError(404, "exam_not_found", "Exam not found.")
    return a


@admin_router.get("/exams", response_model=list[AdminExam])
def admin_exams(admin: AdminUser, db: DbSession):
    return [admin_exam_out(db, a) for a in commerce.exams_for_admin(db)]


@admin_router.patch("/exams/{exam_id}", response_model=AdminExam)
def admin_update_exam(exam_id: uuid.UUID, body: ExamUpdate, request: Request, admin: AdminUser, db: DbSession):
    a = _exam(db, exam_id)
    changes = patch_fields(body, Assessment)
    if changes.get("is_published") and len(a.questions) < MIN_EXAM_QUESTIONS:
        raise ApiError(409, "exam_too_short", f"An exam needs at least {MIN_EXAM_QUESTIONS} questions.")
    # Also when the mark is cleared on a published exam: without one, every score would pass.
    if changes.get("is_published", a.is_published) and a.kind == AssessmentKind.final_exam and not changes.get("pass_percent", a.pass_percent):
        raise ApiError(409, "pass_mark_required", "A published final exam needs a pass mark.")
    for k, v in changes.items():
        setattr(a, k, v)
    db.add(AuditLog(actor_id=admin.id, action="exam.update", target_type="assessment", target_id=str(a.id),
                    details={"changed": sorted(changes), "is_published": a.is_published}, ip=client_ip(request)))
    db.commit()
    return admin_exam_out(db, a)


@admin_router.patch("/exam-questions/{question_id}", response_model=AdminExam)
def admin_update_question(question_id: uuid.UUID, body: QuestionUpdate, request: Request, admin: AdminUser, db: DbSession):
    q = db.get(AssessmentQuestion, question_id)
    a = _exam(db, q.assessment_id) if q else None
    if not q or not a:
        raise ApiError(404, "question_not_found", "Question not found.")
    changes = patch_fields(body, AssessmentQuestion)
    options = changes.get("options", q.options)
    key = changes.get("correct_option", q.correct_option)
    if not 0 <= key < len(options):
        raise ApiError(422, "bad_answer_key", "The correct answer must be one of the options.",
                       details=[{"field": "correct_option", "message": "Out of range"}])
    for k, v in changes.items():
        setattr(q, k, v)
    db.add(AuditLog(actor_id=admin.id, action="exam.question_update", target_type="assessment", target_id=str(a.id),
                    details={"question_id": str(q.id), "changed": sorted(changes)}, ip=client_ip(request)))
    db.commit()
    db.refresh(a)
    return admin_exam_out(db, a)
