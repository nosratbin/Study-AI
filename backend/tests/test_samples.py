"""Sample data for the portals: it fills the screens, never says "sample", and comes out completely."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import seed_samples
from app.db.base import Base
from app.db.session import _make_engine
from app.models import Assessment, AssessmentResult, Certificate, Course, Lesson, MoodCheckin, Role, SupportRequest, TeacherProfile, User
from app.seed import seed_assessments, seed_challenges, seed_courses
from app.seed_plans import seed_plans
from app.services.assessment import score_attempt
from app.services.revenue import kpis
from app.services.samples import PEOPLE, SAMPLE_DOMAIN
from app.services.staff_dashboard import build_admin_dashboard, build_teacher_dashboard


@pytest.fixture()
def db():
    engine = _make_engine("sqlite://")  # foreign keys on, so ON DELETE CASCADE works as it does in Postgres
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False, expire_on_commit=False) as s:
        seed_plans(s)
        seed_courses(s)
        seed_challenges(s)
        seed_assessments(s)
        yield s
    engine.dispose()


def counts(db) -> dict[str, int]:
    return {t.name: db.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables}


def test_samples_fill_the_portals_and_come_out_again(db):
    teacher = User(email="t@example.com", full_name="Real Teacher", role=Role.teacher, teacher_profile=TeacherProfile(is_verified=True))
    admin = User(email="a@example.com", full_name="Real Admin", role=Role.admin)
    db.add_all([teacher, admin])
    db.commit()
    before = counts(db)

    seed_samples.add(db)
    db.commit()
    first = counts(db)
    seed_samples.remove(db)
    seed_samples.add(db)  # a second run replaces, never doubles
    db.commit()
    assert counts(db) == first

    d = build_admin_dashboard(db, admin)
    assert d.stats.students == len(PEOPLE) and d.queues.projects_submitted and d.queues.achievements_pending
    assert d.queues.teacher_applications == 1 and d.queues.messages_open == 2
    assert sum(x.count for x in d.signups) == len(PEOPLE) and sum(x.count for x in d.ai_messages)
    t = build_teacher_dashboard(db, teacher)
    assert t.stats.lessons_completed_7d and t.assessments and t.weak_topics
    assert [c.title for c in t.courses if not c.is_published] == ["My first course"]
    k = kpis(db)
    assert k["mrr"] > 0 and k["institutions_active"] == 2 and k["licenses_unpaid"] == 1

    people = db.scalars(select(User).where(User.email.like(f"%@{SAMPLE_DOMAIN}"))).all()
    assert all(u.password_hash is None for u in people)
    # The owner asked for made-up names instead of the word "sample", in every text column the seed fills.
    course_content = {"lessons", "assessment_questions", "project_challenges"}  # "sample" is a statistics word there
    assert not [(t.name, k, v) for t in Base.metadata.sorted_tables if t.name not in course_content
                for row in db.execute(select(t)).mappings() for k, v in row.items() if isinstance(v, str) and "sample" in v.lower()]
    assert not db.scalar(select(func.count()).select_from(Lesson).join(Course).where(Course.created_by == teacher.id, Lesson.content_md.ilike("%sample%")))
    for r in db.scalars(select(AssessmentResult)):  # marked from the stored keys, never invented
        questions = db.get_one(Assessment, r.assessment_id).questions
        assert r.score == score_attempt(list(questions), r.answers).score
    for model in (Certificate, MoodCheckin, SupportRequest):
        assert db.scalar(select(func.count()).select_from(model)) == 0

    seed_samples.remove(db)
    db.commit()
    assert counts(db) == before


def test_a_sample_course_the_teacher_made_their_own_is_kept(db):
    teacher = User(email="t@example.com", full_name="Real Teacher", role=Role.teacher)
    db.add(teacher)
    db.commit()
    seed_samples.add(db)
    course = db.scalar(select(Course).where(Course.created_by == teacher.id))
    course.title = "Python for HSC"
    db.commit()
    seed_samples.remove(db)
    seed_samples.add(db)
    db.commit()
    assert [c.title for c in db.scalars(select(Course).where(Course.created_by == teacher.id))] == ["Python for HSC"]
