"""Subscription plans (Business & Revenue module, phase 1). Idempotent: missing plans are created, existing ones are
left alone so an admin's price or feature edits survive re-seeding.

Only the AI Tutor daily limit is enforced today. Premium features that have not shipped are listed with
`soon: true`, so the pricing page shows them as coming, never as available.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SubscriptionPlan


def f(label: str, soon: bool = False) -> dict:
    return {"label": label, "soon": soon}


PLANS = [
    {
        "slug": "free", "name": "Free Student", "tagline": "Everything you need to start learning AI.",
        "price_monthly": 0, "price_yearly": 0, "limits": {"ai_messages_per_day": 30},
        "features": [f("AI Tutor: 30 messages a day"), f("All published courses"), f("Placement and skill assessments"),
                     f("Roadmap and Study Planner"), f("Skill Passport with share link")],
    },
    {
        "slug": "plus", "name": "Student Plus", "tagline": "More AI help and deeper progress insight.",
        "price_monthly": 199, "price_yearly": 1990, "limits": {"ai_messages_per_day": 100, "advanced_assessments": True, "learning_analytics": True, "priority_reviews": True},
        "highlight": True,
        "features": [f("Everything in Free"), f("AI Tutor: 100 messages a day"), f("Personalised learning analytics"),
                     f("Advanced assessments"), f("Priority Project Lab reviews")],
    },
    {
        "slug": "pro", "name": "Student Pro", "tagline": "The full AI learning coach for serious builders.",
        "price_monthly": 399, "price_yearly": 3990, "limits": {"ai_messages_per_day": 200, "advanced_assessments": True, "learning_analytics": True,
                   "priority_reviews": True, "ai_coach": True, "mock_interviews": True, "detailed_feedback": True},
        "features": [f("Everything in Plus"), f("AI Tutor: 200 messages a day"), f("AI learning coach"),
                     f("AI mock interviews"), f("Learning academies"), f("Detailed project feedback")],
    },
    {
        "slug": "institution", "name": "Institution", "tagline": "For schools, colleges and universities.",
        "price_monthly": 0, "price_yearly": 0, "contact_sales": True,
        "features": [f("Bulk student accounts"), f("Teacher dashboard and course authoring"), f("Institutional analytics"),
                     f("Admin controls and licence management"), f("Custom learning programmes")],
    },
]


def seed_plans(db: Session) -> int:
    created = 0
    for i, p in enumerate(PLANS):
        if db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == p["slug"])):
            continue
        db.add(SubscriptionPlan(order_index=i, **p))
        created += 1
    db.commit()
    return created
