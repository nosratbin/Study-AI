"""Business & Revenue phase 4: forecasting, subscription analytics, AI cost analysis, insights and performance reports.

Admins only. Results are aggregates: no names, emails, message content or learning records.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select

from app.core.config import get_settings
from app.core.deps import AdminUser, DbSession
from app.core.errors import ApiError
from app.core.rate_limit import client_ip, rate_limit
from app.models import AuditLog, BusinessInsight
from app.services import forecast, intelligence
from app.services.billing import aware
from app.services.llm import LLMProvider, get_llm

router = APIRouter(prefix="/admin", tags=["admin-intelligence"])


@router.get("/revenue/forecast")
def revenue_forecast(admin: AdminUser, db: DbSession):
    return forecast.forecast(db)


@router.get("/revenue/subscriptions")
def subscription_analytics(admin: AdminUser, db: DbSession):
    return forecast.subscription_analytics(db)


@router.get("/revenue/ai-costs")
def ai_costs(admin: AdminUser, db: DbSession, days: int = Query(default=30),
             rate: Annotated[float | None, Query(ge=0, le=1_000_000)] = None):
    if days not in (7, 30, 90):
        raise ApiError(422, "invalid_window", "Choose 7, 30 or 90 days.", details=[{"field": "days", "message": "Choose 7, 30 or 90"}])
    return intelligence.ai_costs(db, days, rate or None)


@router.get("/revenue/performance")
def performance(admin: AdminUser, db: DbSession, period: str = Query(min_length=7, max_length=7)):
    return intelligence.performance(db, period)


def _insight_out(row: BusinessInsight, full: bool = True) -> dict:
    out = {"id": str(row.id), "headline": row.headline, "provider": row.provider, "created_at": aware(row.created_at)}
    if full:
        out |= {"insights": row.content.get("insights", []), "actions": row.content.get("actions", []), "snapshot": row.snapshot}
    return out


@router.get("/insights")
def insights(admin: AdminUser, db: DbSession):
    _, rules = intelligence.snapshot(db)
    rows = db.scalars(select(BusinessInsight).order_by(BusinessInsight.created_at.desc()).limit(10)).all()
    return {
        "rules": rules, "ai_available": get_settings().ai_enabled,
        "latest": _insight_out(rows[0]) if rows else None,
        "history": [_insight_out(r, full=False) for r in rows],
    }


@router.get("/insights/{insight_id}")
def insight(insight_id: uuid.UUID, admin: AdminUser, db: DbSession):
    row = db.get(BusinessInsight, insight_id)
    if not row:
        raise ApiError(404, "insight_not_found", "Summary not found.")
    return _insight_out(row)


@router.post("/insights", status_code=201, dependencies=[Depends(rate_limit("insights", 5, 60))])
def generate(request: Request, admin: AdminUser, db: DbSession, llm: Annotated[LLMProvider, Depends(get_llm)]):
    row = intelligence.generate_insight(db, admin, llm)
    db.add(AuditLog(actor_id=admin.id, action="insight.generate", target_type="business_insight", target_id=str(row.id),
                    details={"provider": row.provider, "at": datetime.now(UTC).isoformat()}, ip=client_ip(request)))
    db.commit()
    return _insight_out(row)
