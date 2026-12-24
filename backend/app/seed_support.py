"""Helplines and services for the MindCare support list, read on official pages and seeded as unverified.

Students only see verified entries, so nothing here is shown until an admin has rung the number, checked the hours and
pressed Verify. Idempotent: an entry is only created if none with the same name exists.

Left out because no official page confirmed them on 2026-12-24: 999 (certificate expired), 109 (number only in an
image), Kaan Pete Roi (its address now redirects to an unrelated site) and Moner Bondhu (address doesn't resolve).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SupportResource
from app.models.enums import SupportResourceKind as K

RESOURCES: list[dict] = [
    {
        "name": "Child Helpline 1098", "kind": K.helpline, "phone": "1098", "hours": "24 hours, every day including holidays",
        "description": "The government's helpline for children, run by the Department of Social Services. A child can call, "
                       "or anyone can call for a child. It also gives counselling by phone.",
        "url": "https://dss.gov.bd/pages/static-pages/6922deb1933eb65569e1cab0", "languages": ["bn"], "cost_note": "Free",
        "source_note": "dss.gov.bd page 'শিশু সহায়তায় ফোন ১০৯৮', read 2026-12-24: toll-free, 24 hours including holidays. "
                       "The page's own date is 25 Aug 2024 and it doesn't state the languages. Ring to confirm before verifying.",
    },
    {
        "name": "Shastho Batayon 16263", "kind": K.helpline, "phone": "16263", "hours": "24 hours, every day",
        "description": "The government health line. Press 0 to talk to a doctor. It is for general health questions; the page "
                       "doesn't mention mental health.",
        "url": "https://16263.dghs.gov.bd", "languages": ["bn"], "cost_note": "Normal mobile call charge",
        "source_note": "16263.dghs.gov.bd, read 2026-12-24: 24 hours, no charge beyond the normal mobile bill. No date on the "
                       "page and languages not stated. Ring to confirm before verifying.",
    },
    {
        "name": "National Institute of Mental Health, Dhaka", "kind": K.organisation, "phone": "+88 02-223374409", "hours": None,
        "description": "The government's specialised mental health hospital, at Sher-e-Bangla Nagar, Dhaka-1207.",
        "url": "https://nimh.gov.bd/contact.php", "languages": ["bn"], "cost_note": None,
        "source_note": "nimh.gov.bd/contact.php, read 2026-12-24 (site updated 31 Aug 2026): hospital numbers 02-223374409 and "
                       "02-223374410. A third number, 01340-337733, links to a different WhatsApp number, so it is left out. "
                       "Hours, cost and languages are not stated. Ring to confirm before verifying.",
    },
]


def seed_support(db: Session) -> int:
    created = 0
    for item in RESOURCES:
        if db.scalar(select(SupportResource.id).where(SupportResource.name == item["name"])):
            continue
        db.add(SupportResource(**item))
        created += 1
    db.commit()
    return created
