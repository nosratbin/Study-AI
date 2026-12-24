"""Sample students: made-up people with believable learning activity, so staff screens have something to show.

Used for guest staff (services/guest.py) and for the live portals (app/seed_samples.py). They look like real accounts on screen;
the addresses use the reserved .invalid domain and there is no password, so nobody can sign in as one of them.
Test scores are real scores: the sample picks answers and `score_attempt` marks them against the stored keys.
"""

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AIConversation, AIMessage, Assessment, AssessmentResult, Course, LearningProgress, Lesson, Project, ProjectChallenge, Role,
    SkillRecord, StudentProfile, TeacherApplication, TeacherProfile, User,
)
from app.models.enums import (
    AssessmentKind, AssessmentTier, ChatRole, EducationLevel, Language, ProgressStatus, ProjectStatus, SkillKind, TeacherApplicationStatus, VerificationStatus,
)
from app.services.assessment import recommend_level, score_attempt
from app.services.revenue import DHAKA

SAMPLE_DOMAIN = "people.iccheghuri.invalid"  # samples among real users; guest samples use the guest domain
SAMPLE_PREFIX = "student-"
APPLICANT_PREFIX = "teacher-"  # guest mode only: made-up teachers waiting in the guest admin's queue

_S, _C, _U = EducationLevel.school, EducationLevel.college, EducationLevel.university
# Made-up names: a web search found no real institution called any of these (24 Dec 2026).
INSTITUTIONS = {_S: "Nodipar Model School", _C: "Kashbon College", _U: "Surma Valley University"}


@dataclass(frozen=True)
class Person:
    name: str
    level: EducationLevel
    year: str
    district: str
    interests: tuple[str, ...]
    joined: int  # days ago
    quiet: int  # days since they last did anything
    project: ProjectStatus | None = None
    achievement: tuple[SkillKind, str] | None = None

    @property
    def slug(self) -> str:
        return self.name.lower().replace(" ", "-")


# The first GUEST_COUNT are also what guest staff see, so they cover every level, a project queue and achievements.
GUEST_COUNT = 10
PEOPLE = [
    Person("Ayesha Rahman", _S, "Class 8", "Dhaka", ("Python", "Robotics"), 24, 0, None, (SkillKind.competition, "School science fair")),
    Person("Tanvir Hasan", _C, "HSC 1st year", "Chattogram", ("Data Science", "Mathematics"), 27, 0, ProjectStatus.submitted),
    Person("Nusrat Jahan", _C, "HSC 2nd year", "Rajshahi", ("Machine Learning", "Research"), 18, 1, None, (SkillKind.leadership, "Science club president")),
    Person("Arif Hossain", _U, "3rd year, CSE", "Sylhet", ("Machine Learning", "Competitions"), 27, 0, ProjectStatus.submitted),
    Person("Mim Akter", _S, "Class 9", "Khulna", ("AI Fundamentals",), 12, 2, ProjectStatus.reviewed),
    Person("Rakib Uddin", _U, "2nd year, EEE", "Gazipur", ("Robotics", "Python"), 18, 1, ProjectStatus.reviewed),
    Person("Sadia Islam", _C, "HSC 1st year", "Cumilla", ("Web Development",), 9, 0, ProjectStatus.submitted),
    Person("Fahim Chowdhury", _S, "Class 10", "Barishal", ("Mathematics", "Python"), 17, 8),
    Person("Lamia Sultana", _U, "4th year, Statistics", "Dhaka", ("Data Science", "Research"), 24, 0, ProjectStatus.draft, (SkillKind.volunteering, "Taught basic computing to 20 children")),
    Person("Imran Kabir", _C, "HSC 2nd year", "Mymensingh", ("Machine Learning",), 6, 1),
    Person("Tasnim Haque", _S, "Class 7", "Rangpur", ("Robotics",), 17, 3, None, (SkillKind.cultural, "Inter-school debate finalist")),
    Person("Shuvo Das", _C, "HSC 1st year", "Jashore", ("Python", "Competitions"), 28, 0, ProjectStatus.reviewed),
    Person("Priya Saha", _U, "1st year, CSE", "Khulna", ("AI Fundamentals", "Web Development"), 12, 0, ProjectStatus.submitted),
    Person("Nayeem Khan", _S, "Class 9", "Bogura", ("Python",), 3, 0),
    Person("Rumana Begum", _C, "HSC 2nd year", "Noakhali", ("Data Science",), 22, 12),
    Person("Sabbir Ahmed", _U, "3rd year, Physics", "Rajshahi", ("Research", "Machine Learning"), 18, 2, ProjectStatus.submitted, (SkillKind.award, "Department best poster")),
    Person("Maliha Noor", _S, "Class 10", "Dhaka", ("AI Fundamentals", "Mathematics"), 9, 0, ProjectStatus.reviewed),
    Person("Jubayer Alam", _C, "HSC 1st year", "Narayanganj", ("Web Development", "Python"), 13, 1),
    Person("Tania Ferdous", _U, "2nd year, Economics", "Chattogram", ("Data Science",), 24, 4, ProjectStatus.draft),
    Person("Omar Faruk", _S, "Class 8", "Sylhet", ("Robotics", "Python"), 18, 15),
    Person("Jannatul Mawa", _C, "HSC 2nd year", "Dinajpur", ("Research",), 6, 0, None, (SkillKind.sport, "District athletics, 100 m bronze")),
    Person("Rifat Mahmud", _U, "4th year, CSE", "Dhaka", ("Machine Learning", "Competitions"), 17, 0, ProjectStatus.reviewed),
    Person("Shaila Parvin", _S, "Class 9", "Faridpur", ("AI Fundamentals",), 3, 0),
    Person("Hridoy Barua", _C, "HSC 1st year", "Cox's Bazar", ("Mathematics", "Machine Learning"), 17, 1),
]

QUESTIONS = [
    "What is the difference between AI and machine learning?", "Why do we split data into training and test sets?",
    "Can you explain overfitting with a simple example?", "How does a for loop work in Python?",
    "What does a confusion matrix show?", "মেশিন লার্নিং কী, সহজ ভাষায় বুঝিয়ে দাও", "ডেটা পরিষ্কার করা কেন দরকার?",
    "What is bias in an AI system?", "How do I read a CSV file with pandas?", "Which project should I try after this lesson?",
]


def _moment(now: datetime, days_ago: int, rng: random.Random) -> datetime:
    """A time in the Bangladesh afternoon or evening, never in the future."""
    at = (now.astimezone(DHAKA) - timedelta(days=days_ago)).replace(hour=rng.randint(12, 21), minute=rng.randint(0, 59), second=0, microsecond=0)
    return min(at.astimezone(UTC), now - timedelta(minutes=rng.randint(5, 90)))


def add_students(db: Session, people: list[Person], *, domain: str, is_guest: bool, reviewer: User | None = None) -> list[User]:
    """Create the people with their activity up to now. Needs seeded content to be interesting, and works without it."""
    now = datetime.now(UTC)
    lessons: dict[EducationLevel, list[list[Lesson]]] = defaultdict(list)
    rows = db.execute(select(Course.id, Course.level, Lesson.id).join(Lesson, Lesson.course_id == Course.id)
                      .where(Course.is_published.is_(True)).order_by(Course.order_index, Course.title, Lesson.order_index)).all()
    by_course: dict = defaultdict(list)
    for course_id, level, lesson_id in rows:
        by_course[(level, course_id)].append((course_id, lesson_id))
    for (level, _), items in by_course.items():
        lessons[level].append(items)
    tests = db.scalars(select(Assessment).options(selectinload(Assessment.questions)).where(
        Assessment.is_published.is_(True), Assessment.kind == AssessmentKind.practice, Assessment.tier == AssessmentTier.basic)
        .order_by(Assessment.is_placement.desc(), Assessment.title)).all()
    challenges = db.scalars(select(ProjectChallenge).where(ProjectChallenge.is_published.is_(True))
                            .order_by(ProjectChallenge.order_index, ProjectChallenge.title)).all()
    users = []
    for i, p in enumerate(people):
        rng = random.Random(p.name)  # the same person behaves the same way on every run
        joined, last = _moment(now, p.joined, rng), _moment(now, p.quiet, rng)
        u = User(email=f"{SAMPLE_PREFIX}{p.slug}@{domain}", full_name=p.name, role=Role.student, is_guest=is_guest,
                 email_verified_at=joined, last_login_at=last, created_at=joined)
        minor = p.level != _U
        u.student_profile = StudentProfile(
            education_level=p.level, recommended_level=p.level, institution=INSTITUTIONS[p.level], class_or_year=p.year,
            district=p.district, birth_year=now.year - {_S: 14, _C: 17, _U: 21}[p.level], is_minor=minor,
            guardian_consent_at=joined if minor else None, interests=list(p.interests), onboarding_completed=True,
            preferred_language=Language.bn if i % 3 == 1 else Language.en,
        )
        db.add(u)
        db.flush()
        users.append(u)
        days = [d for d in range(p.joined, p.quiet - 1, -1) if d in (p.joined, p.quiet) or rng.random() < 0.55]
        _learn(db, u, lessons[p.level], days, now, rng)
        _take_tests(db, u, [t for t in tests if t.questions and (t.is_placement or t.level in (None, p.level))], days, now, rng)
        _ask_tutor(db, u, days, now, rng)
        if p.project:
            _build_project(db, u, p, [c for c in challenges if c.level == p.level], reviewer, now, rng)
        if p.achievement:
            kind, title = p.achievement
            db.add(SkillRecord(user_id=u.id, kind=kind, title=title, description=f"Added from {INSTITUTIONS[p.level]}.",
                               issued_by=INSTITUTIONS[p.level], achieved_on=now - timedelta(days=60 + 9 * i),
                               verification_status=VerificationStatus.unverified, created_at=_moment(now, p.quiet + 1, rng)))
    db.flush()
    return users


def application(u: User, level: EducationLevel, position: str, note: str, *, days_ago: int, checked: bool) -> TeacherApplication:
    """A made-up teacher's application. `checked` = they gave a staff page and confirmed a work email."""
    at = datetime.now(UTC) - timedelta(days=days_ago, hours=3)
    site = f"{INSTITUTIONS[level].lower().replace(' ', '-')}.invalid"  # reserved: the link and the address lead nowhere
    return TeacherApplication(
        user_id=u.id, status=TeacherApplicationStatus.pending, institution=INSTITUTIONS[level], position=position, note=note,
        subjects=list(u.teacher_profile.expertise), proof_url=f"https://{site}/teachers", created_at=at, updated_at=at,
        work_email=f"{u.full_name.lower().replace(' ', '.')}@{site}" if checked else None,
        work_email_verified_at=at + timedelta(minutes=4) if checked else None)


def add_applicants(db: Session, *, domain: str) -> None:
    for name, level, position, subjects, note, days, checked in (
        ("Nadia Karim", _C, "Lecturer, ICT", ["Python", "ICT"], "I teach HSC ICT and want to publish my Python notes as a course.", 2, True),
        ("Mahin Reza", _S, "Assistant teacher, Mathematics", ["Mathematics"], "Our head teacher can confirm by phone.", 0, False),
    ):
        u = User(email=f"{APPLICANT_PREFIX}{name.lower().replace(' ', '-')}@{domain}", full_name=name, role=Role.teacher, is_guest=True,
                 email_verified_at=datetime.now(UTC), created_at=datetime.now(UTC) - timedelta(days=days, hours=4))
        u.teacher_profile = TeacherProfile(institution=INSTITUTIONS[level], expertise=subjects, is_verified=False)
        db.add(u)
        db.flush()
        db.add(application(u, level, position, note, days_ago=days, checked=checked))
    db.flush()


def _learn(db: Session, u: User, courses: list[list], days: list[int], now: datetime, rng: random.Random) -> None:
    # The last lesson of a course stays open: finishing one issues a certificate that anyone can look up.
    start = rng.randrange(len(courses)) if courses else 0
    todo = [x for c in courses[start:] + courses[:start] for x in c[:-1]]
    for d in days:
        at = _moment(now, d, rng)
        for _ in range(rng.choice((1, 1, 2, 3))):
            if not todo:
                return
            course_id, lesson_id = todo.pop(0)
            at = min(at + timedelta(minutes=rng.randint(8, 25)), now)
            db.add(LearningProgress(user_id=u.id, course_id=course_id, lesson_id=lesson_id, status=ProgressStatus.completed, percent=100,
                                    completed_at=at, created_at=at, updated_at=at))


def _take_tests(db: Session, u: User, tests: list[Assessment], days: list[int], now: datetime, rng: random.Random) -> None:
    ability = rng.uniform(0.6, 0.97)
    placement, topics = [t for t in tests if t.is_placement][:1], [t for t in tests if not t.is_placement]
    chosen = placement + rng.sample(topics, min(len(topics), rng.randint(0, 3)))
    for t, d in zip(chosen, sorted(rng.sample(days, min(len(days), len(chosen))), reverse=True), strict=False):
        answers = {}
        for q in t.questions:
            wrong = [o for o in range(len(q.options)) if o != q.correct_option]
            knows = rng.random() < ability - 0.08 * (q.difficulty - 1)
            answers[str(q.id)] = q.correct_option if knows or not wrong else rng.choice(wrong)
        s, at = score_attempt(list(t.questions), answers), _moment(now, d, rng)
        level = recommend_level(s) if t.is_placement else None
        if level:
            u.student_profile.recommended_level = level
        db.add(AssessmentResult(
            user_id=u.id, assessment_id=t.id, score=s.score, max_score=s.max_score, answers=s.answers, recommended_level=level,
            topic_breakdown={"topics": s.topic_breakdown, "difficulty": {str(k): v for k, v in s.difficulty_breakdown.items()}},
            created_at=at - timedelta(minutes=10), completed_at=at, updated_at=at))


def _ask_tutor(db: Session, u: User, days: list[int], now: datetime, rng: random.Random) -> None:
    asked = rng.sample(QUESTIONS, rng.randint(0, 6))
    if not asked:
        return
    conv = AIConversation(user_id=u.id, title=asked[0][:200], language=u.student_profile.preferred_language)
    db.add(conv)
    db.flush()
    for q in asked:
        at = _moment(now, rng.choice(days), rng)
        db.add(AIMessage(conversation_id=conv.id, role=ChatRole.user, content=q, created_at=at))
        db.add(AIMessage(conversation_id=conv.id, role=ChatRole.assistant, content="Let's look at that step by step.", tokens=rng.randint(300, 1100),
                         created_at=at + timedelta(seconds=6)))


def _build_project(db: Session, u: User, p: Person, challenges: list[ProjectChallenge], reviewer: User | None, now: datetime,
                   rng: random.Random) -> None:
    c = rng.choice(challenges) if challenges else None
    status = p.project if reviewer or p.project != ProjectStatus.reviewed else ProjectStatus.submitted
    sent = _moment(now, p.quiet + 2, rng)
    reviewed = status == ProjectStatus.reviewed
    db.add(Project(
        user_id=u.id, title=c.title if c else "Exam score analysis", level=p.level, challenge_id=c.id if c else None, status=status,
        description="A small project using a public dataset, with notes on what worked and what didn't.",
        documentation="Loaded a small dataset, cleaned the missing values and compared two simple models. The second one was better on the "
                      "test set, but it still makes mistakes on short answers. Next I would collect more examples.",
        repo_url="https://github.com/example/exam-score-analysis", created_at=sent - timedelta(days=2),
        submitted_at=None if status == ProjectStatus.draft else sent,
        feedback="Clear steps and an honest note about the limits. Try adding a chart that compares the two models." if reviewed else None,
        reviewed_by=reviewer.id if reviewed else None, reviewed_at=min(sent + timedelta(days=1), now) if reviewed else None,
    ))
