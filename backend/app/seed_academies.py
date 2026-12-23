"""Business & Revenue phase 5: learning academies, products and plan flags (seeded by `python -m app.seed`).

Academies are code-owned like the catalogue: their courses and texts are synced on every run.
Products are created once; after that an admin owns their price and status (/admin/products).
An academy opens when at least one of its courses has lessons. With none it shows as "Coming soon" and can't be
bought. Nothing here invents content: academies only group existing catalogue courses and project challenges.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Academy, Product, SubscriptionPlan
from app.models.enums import ProductKind

ACADEMY_PRICE = 999  # BDT, one-off. Proposed; needs market validation like the plan prices.

ACADEMIES: list[dict] = [
    {
        "slug": "python", "name": "Python Programming",
        "summary": "From your first program to clean, object-oriented Python.",
        "description": "Start with Scratch and Python basics, move on to data structures, functions and classes, then "
                       "algorithms. Finish with a capstone project reviewed by a teacher and a final exam.",
        "courses": ["scratch-python-school", "python-oop-college", "algorithms-advanced-python-university"],
        "capstone": "python-quiz-game",
    },
    {
        "slug": "ai-ml", "name": "AI & Machine Learning",
        "summary": "How machines learn, from the first ideas to transformers and AI agents.",
        "description": "Understand what AI is and how to use it fairly, apply classic machine learning with scikit-learn, "
                       "then create with deep learning, language models and agents.",
        "courses": ["ai-ml-basics-school", "ml-regression-classification-college", "deep-learning-nlp-intro-college",
                    "ml-reinforcement-learning-university", "cnn-rnn-transformers-university", "nlp-llms-rag-university",
                    "ai-agents-university"],
        "capstone": "bangla-sentiment-baseline",
    },
    {
        "slug": "data-science", "name": "Data Science",
        "summary": "Collect, clean, analyse and explain data.",
        "description": "Statistics and charts, pandas, SQL and the maths behind machine learning, then building data "
                       "pipelines.",
        "courses": ["data-statistics-charts-school", "data-science-python-college", "sql-databases-college",
                    "maths-for-ml-college", "data-engineering-university"],
        "capstone": "exam-score-analysis",
    },
    {
        "slug": "career", "name": "Career Preparation",
        "summary": "The tools and habits employers expect, and a portfolio to show them.",
        "description": "Version control with Git and GitHub, how a business works, shipping models to production and "
                       "turning research into a product. Pair it with the Career Navigator and your Skill Passport.",
        "courses": ["git-github-university", "business-fundamentals-college", "mlops-deployment-university",
                    "ai-research-product-university"],
        "capstone": "rag-study-helper",
    },
    {
        "slug": "web-development", "name": "Web Development",
        "summary": "HTML, CSS, JavaScript and building for the web.",
        "description": "Build pages with HTML and CSS, make them react with JavaScript, then write a complete app with an API, "
                       "a database, sign-in, tests and deployment.",
        "courses": ["html-css-school", "javascript-web-college", "fullstack-web-university"],
        "capstone": "community-notice-board",
    },
]

PRODUCTS: list[dict] = [
    {"slug": "verified-certificate", "kind": ProductKind.verified_certificate, "name": "Verified certificate", "price": 299,
     "description": "Take the course's timed final exam. Pass it and your certificate shows the Verified badge and your score."},
    {"slug": "project-evaluation", "kind": ProductKind.project_evaluation, "name": "Project evaluation", "price": 199,
     "description": "A teacher reviews your submitted project first and scores it out of 100 against the rubric."},
]


def seed_academies(db: Session) -> dict[str, int]:
    stats = {"academies": 0, "products": 0}
    for i, a in enumerate(ACADEMIES):
        row = db.scalar(select(Academy).where(Academy.slug == a["slug"]))
        if row is None:
            row = Academy(slug=a["slug"])
            db.add(row)
            stats["academies"] += 1
        row.name, row.summary, row.description = a["name"], a["summary"], a["description"]
        row.course_slugs, row.capstone_slug, row.order_index = a["courses"], a["capstone"], i
        db.flush()
        if not db.scalar(select(Product).where(Product.academy_id == row.id)):
            db.add(Product(slug=f"academy-{a['slug']}", kind=ProductKind.academy, name=f"{a['name']} Academy",
                           description=a["summary"], price=ACADEMY_PRICE, academy_id=row.id, included_in_plans=["pro"]))
            stats["products"] += 1
    for p in PRODUCTS:
        if not db.scalar(select(Product).where(Product.slug == p["slug"])):
            db.add(Product(**p, included_in_plans=[]))
            stats["products"] += 1
    sync_plan_features(db)
    db.commit()
    return stats


def sync_plan_features(db: Session) -> None:
    """Switch on the plan features that have shipped. Only these keys change, so an admin's other plan edits survive."""
    shipped = {"Personalised learning analytics", "Advanced assessments", "Priority Project Lab reviews",
               "AI learning coach", "AI mock interviews", "Detailed project feedback", "Learning academies"}
    flags_for = {"plus": ("advanced_assessments", "learning_analytics", "priority_reviews"),
                 "pro": ("advanced_assessments", "learning_analytics", "priority_reviews", "ai_coach", "mock_interviews", "detailed_feedback")}
    for plan in db.scalars(select(SubscriptionPlan).where(SubscriptionPlan.slug.in_(list(flags_for)))):
        flags = {k: True for k in flags_for[plan.slug] if k not in (plan.limits or {})}
        if flags:
            plan.limits = {**(plan.limits or {}), **flags}
        plan.features = [{**f, "soon": False} if f.get("label") in shipped else f for f in plan.features or []]
