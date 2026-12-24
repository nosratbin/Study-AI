"""Sample data for the live admin and teacher portals, so lists, charts and queues can be tried before real students arrive.

    python -m app.seed_samples            # add it, or replace it with a fresh copy (dates move to today)
    python -m app.seed_samples --remove   # take all of it out again

Everything is made up, and nothing on screen says so except the notes on institutions and partners. People use an address at
SAMPLE_DOMAIN, have no password and can't sign in. Expenses and the coupon are found by name plus an empty `created_by`.
It counts in the portal numbers, revenue included, until removed. It never touches MindCare (invented support requests could
hide a real one), the audit log, or opportunities.
"""

import argparse
import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import (
    ContactMessage, Coupon, Course, Expense, Institution, InstitutionAssignment, InstitutionLicense, InstitutionMember, Lesson, Partner,
    Payment, Role, Subscription, SubscriptionPlan, TeacherProfile, User,
)
from app.models.enums import (
    BillingCycle, CouponKind, EducationLevel, ExpenseCategory, InstitutionKind, InstitutionStatus, MemberRole, PartnerKind, PartnerStatus,
    PaymentProvider, PaymentStatus, SubscriptionStatus, TeacherApplicationStatus,
)
from app.services import billing
from app.services.institutions import new_invoice_number, today
from app.services.samples import INSTITUTIONS, PEOPLE, SAMPLE_DOMAIN, add_students, application

VENDORS = {"Hosting": "Jonakpukur Hosting", "AI API usage": "Dhrubotara AI", "Campus posters": "Rongtuli Print"}
COUPON = "KASHFUL10"
COURSE_SLUG = "first-course-"
COURSE_TITLE = "My first course"

LESSONS = [
    ("Start here", "What this draft is for", "This is a **practice draft**. Only you and the admins can see it.\n\n"
     "- Change the title, the text or the order of the lessons.\n- Use **Preview** to see what a student sees.\n"
     "- Delete the course when you have finished looking around."),
    ("Start here", "Writing a lesson", "Lessons use Markdown.\n\n## A heading\n\nA short paragraph, then a list:\n\n1. Say what the student will learn.\n"
     "2. Show one example.\n3. Ask one question.\n\n```python\nprint(\"Hello from a code block\")\n```"),
    ("Going further", "Before you publish", "Every lesson needs some text before a course can be published. Read it once on a phone, "
     "check the time estimate, then publish."),
]


def remove(db: Session) -> dict[str, int]:
    """Delete by marker. Related rows go with them (ON DELETE CASCADE). A draft course somebody renamed is theirs now, so it stays."""
    at = f"%@{SAMPLE_DOMAIN}"
    targets = {
        "institutions": (Institution, Institution.contact_email.like(at)),
        "partners": (Partner, Partner.contact_email.like(at)),
        "draft courses": (Course, Course.slug.like(f"{COURSE_SLUG}%") & (Course.title == COURSE_TITLE) & Course.is_published.is_(False)),
        "expenses": (Expense, Expense.vendor.in_(VENDORS.values()) & Expense.created_by.is_(None)),
        "coupons": (Coupon, (Coupon.code == COUPON) & Coupon.created_by.is_(None)),
        "contact messages": (ContactMessage, ContactMessage.email.like(at)),
        "people": (User, User.email.like(at)),
    }
    out = {name: db.execute(delete(model).where(where).execution_options(synchronize_session=False)).rowcount
           for name, (model, where) in targets.items()}
    db.expire_all()
    return out


def add(db: Session) -> dict[str, int]:
    now, rng = datetime.now(UTC), random.Random(1)
    reviewer = _teacher(db, "Farhana Yasmin", EducationLevel.school, verified=True, now=now, days=40)
    waiting = _teacher(db, "Kamrul Islam", EducationLevel.college, verified=False, now=now, days=2)
    done = application(reviewer, EducationLevel.school, "Assistant teacher, ICT", "I teach ICT and Python to Classes 8 to 10.", days_ago=39, checked=True)
    done.status, done.checks, done.decided_at = TeacherApplicationStatus.approved, ["work_email", "staff_page"], now - timedelta(days=38)
    done.decision_note = "Listed on the school's staff page, and the work email belongs to the same site."
    db.add_all([done, application(waiting, EducationLevel.college, "Lecturer, Statistics", "I'd like to publish a short course on data analysis.",
                                  days_ago=1, checked=True)])
    students = add_students(db, PEOPLE, domain=SAMPLE_DOMAIN, is_guest=False, reviewer=reviewer)
    out = {"people": len(students) + 2, "payments": _payments(db, students, now, rng), "institutions": _institutions(db, students, reviewer, now),
           "draft courses": _drafts(db)}
    db.add_all([
        Partner(name="Alokdhara Foundation", kind=PartnerKind.ngo, status=PartnerStatus.active, contact_name="Selina Hoque",
                contact_email=f"foundation@{SAMPLE_DOMAIN}", agreement_start=today() - timedelta(days=45), agreement_end=today() + timedelta(days=320),
                committed_amount=50000, notes="Made-up partner."),
        Partner(name="Kochuripana Software", kind=PartnerKind.corporate, status=PartnerStatus.prospect, contact_name="Ashraful Kabir",
                contact_email=f"company@{SAMPLE_DOMAIN}", notes="Made-up partner."),
        Coupon(code=COUPON, description="10% off, switched off", kind=CouponKind.percent, value=10, is_active=False),
    ])
    for back in (5, 35, 65):
        for category, text, amount in ((ExpenseCategory.hosting, "Hosting", 2400), (ExpenseCategory.ai_api, "AI API usage", 1500),
                                       (ExpenseCategory.marketing, "Campus posters", 1200)):
            db.add(Expense(category=category, description=text, vendor=VENDORS[text], amount=amount - 6 * back,
                           incurred_on=today() - timedelta(days=back)))
    for name, subject, message, hours, handled in (
        ("Rezaul Karim", "Can our college join?", "We have about 120 HSC students. How do licences work?", 5, False),
        ("Shirin Akhter", "Lesson text is small on my phone", "Could the lesson page have a larger text option?", 30, False),
        ("Mahbub Alam", "Thank you", "My daughter finished her first Python lesson yesterday.", 100, True),
    ):
        db.add(ContactMessage(name=name, email=f"{name.lower().replace(' ', '.')}@{SAMPLE_DOMAIN}", subject=subject, message=message,
                              handled=handled, created_at=now - timedelta(hours=hours)))
    db.flush()
    return out


def _teacher(db: Session, name: str, level: EducationLevel, *, verified: bool, now: datetime, days: int) -> User:
    u = User(email=f"{name.lower().replace(' ', '.')}@{SAMPLE_DOMAIN}", full_name=name, role=Role.teacher,
             email_verified_at=now - timedelta(days=days), created_at=now - timedelta(days=days), last_login_at=now - timedelta(days=min(days, 1)))
    u.teacher_profile = TeacherProfile(institution=INSTITUTIONS[level], expertise=["Python", "Data Science"], is_verified=verified,
                                       bio="Teaches Python and data science.")
    db.add(u)
    db.flush()
    return u


def _payments(db: Session, students: list[User], now: datetime, rng: random.Random) -> int:
    """Test-gateway payments with their subscription and invoice, as a real checkout would leave them."""
    plans = {p.slug: p for p in db.scalars(select(SubscriptionPlan).where(SubscriptionPlan.slug.in_(("plus", "pro"))))}
    monthly, yearly = BillingCycle.monthly, BillingCycle.yearly
    paid, failed, refunded = PaymentStatus.paid, PaymentStatus.failed, PaymentStatus.refunded
    made = 0
    for i, slug, cycle, status in ((1, "plus", monthly, paid), (3, "pro", monthly, paid), (5, "plus", yearly, paid), (8, "pro", monthly, paid),
                                   (11, "plus", monthly, paid), (15, "plus", monthly, refunded), (17, "plus", monthly, failed)):
        plan = plans.get(slug)
        if not plan:
            continue
        user, amount = students[i], billing.price(plan, cycle)
        at = min(billing.aware(user.created_at) + timedelta(days=rng.randint(1, 5)), now - timedelta(hours=2))
        pay = Payment(user_id=user.id, plan=plan, billing_cycle=cycle, amount=amount, list_amount=amount, provider=PaymentProvider.test,
                      status=status, tran_id=billing.new_tran_id(), created_at=at, updated_at=at)
        db.add(pay)
        made += 1
        if status == failed:
            pay.failure_reason = "The student closed the payment page."
            continue
        end = billing.period_end(at, cycle)
        sub = Subscription(user_id=user.id, plan_id=plan.id, billing_cycle=cycle, status=SubscriptionStatus.active, current_period_start=at,
                           current_period_end=end, created_at=at)
        if status == refunded:
            pay.refunded_at, pay.refund_reason = at + timedelta(days=1), "Bought the wrong plan."
            sub.status, sub.ended_at, sub.canceled_at = SubscriptionStatus.canceled, pay.refunded_at, pay.refunded_at
        db.add(sub)
        db.flush()
        pay.paid_at, pay.subscription_id = at, sub.id
        billing.issue_invoice(db, pay, user, at, at, end)
    return made


def _institutions(db: Session, students: list[User], teacher: User, now: datetime) -> int:
    plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == "plus"))
    paid_for = {1, 3, 5, 8, 11}  # students who bought their own plan stay out of the licence
    specs = ((InstitutionKind.school, EducationLevel.school, "Dhaka", "Rokeya Banu", InstitutionStatus.verified, 40, 90),
             (InstitutionKind.university, EducationLevel.university, "Sylhet", "Anwar Siddique", InstitutionStatus.verified, 25, 10),
             (InstitutionKind.college, EducationLevel.college, "Rajshahi", "Mosharraf Ali", InstitutionStatus.pending, 0, 0))
    for kind, level, district, contact, status, seats, started in specs:
        verified = status == InstitutionStatus.verified
        # No join code: nobody can join a made-up institution by guessing one.
        inst = Institution(name=INSTITUTIONS[level], kind=kind, district=district, contact_name=contact, status=status,
                           contact_email=f"{kind.value}@{SAMPLE_DOMAIN}", verified_at=now - timedelta(days=started) if verified else None,
                           notes="Made-up institution.")
        db.add(inst)
        db.flush()
        for i, s in enumerate(students):
            if verified and i not in paid_for and s.student_profile.education_level == level:
                db.add(InstitutionMember(institution_id=inst.id, user_id=s.id, role=MemberRole.student))
        if kind == InstitutionKind.school:
            db.add(InstitutionMember(institution_id=inst.id, user_id=teacher.id, role=MemberRole.teacher))
            course = db.scalar(select(Course.id).where(Course.level == level, Course.is_published.is_(True)).order_by(Course.order_index, Course.title))
            if course:
                db.add(InstitutionAssignment(institution_id=inst.id, course_id=course, note="Finish before the term exam", due_on=today() + timedelta(days=14)))
        if verified and plan:
            start = today() - timedelta(days=started)
            lic = InstitutionLicense(institution_id=inst.id, plan_id=plan.id, seats=seats, amount=seats * 600, starts_on=start,
                                     ends_on=start + timedelta(days=364), contract_ref=f"{kind.value.upper()}-01")
            db.add(lic)
            db.flush()
            if kind == InstitutionKind.school:
                lic.paid_at = now - timedelta(days=started - 3)
                lic.payment_method, lic.payment_ref, lic.invoice_number = "test", "TEST-01", new_invoice_number(lic, lic.paid_at)
    return len(specs)


def _drafts(db: Session) -> int:
    """An unpublished course for each real teacher, so "My courses" shows how authoring works."""
    teachers = db.scalars(select(User).where(User.role == Role.teacher, User.is_active.is_(True), User.is_guest.is_(False),
                                             User.email.not_like(f"%@{SAMPLE_DOMAIN}"))).all()
    made = 0
    for t in teachers:
        slug = f"{COURSE_SLUG}{t.id.hex}"
        if db.scalar(select(Course.id).where(Course.slug == slug)):  # they renamed or published it
            continue
        c = Course(slug=slug, title=COURSE_TITLE, level=EducationLevel.college, category="ai_fundamentals", created_by=t.id, is_published=False, order_index=999,
                   description="A draft to practise with. Students can't see it.", estimated_hours=1)
        c.lessons = [Lesson(module=m, title=title, content_md=md, order_index=i, duration_min=5) for i, (m, title, md) in enumerate(LESSONS)]
        db.add(c)
        made += 1
    return made


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--remove", action="store_true", help="delete the made-up data and add nothing")
    args = parser.parse_args()
    with SessionLocal() as db:  # one transaction: a failure leaves the old sample data in place
        print("removed:", remove(db))
        if not args.remove:
            print("added:", add(db))
        db.commit()


if __name__ == "__main__":
    main()
