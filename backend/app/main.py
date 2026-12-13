import os

from fastapi import FastAPI
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    academies,
    admin,
    admin_care,
    admin_users,
    ai,
    assessments,
    auth,
    billing,
    careers,
    coach,
    courses,
    google,
    institutions,
    intelligence,
    mindcare,
    notifications,
    opportunities,
    planner,
    projects,
    public,
    skills,
    students,
    teacher,
)
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging, install_request_logging


def create_app() -> FastAPI:
    s = get_settings()
    configure_logging("WARNING" if s.environment == "test" else "INFO")
    app = FastAPI(
        title=s.app_name,
        version="0.1.0",
        description="IccheGhuri — national AI education & student development platform (MVP).",
        # The schema maps every admin route, so production doesn't publish it.
        docs_url=None if s.environment == "production" else "/api/docs",
        openapi_url=None if s.environment == "production" else "/api/openapi.json",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Client-Type", "X-Request-ID"],
    )
    if os.environ.get("VERCEL"):
        # Vercel imports app.main:app directly (no app.serve), and its edge sets X-Forwarded-For; the rate limiter needs the real IP.
        app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
    install_request_logging(app)
    install_error_handlers(app)

    for r in (public.router, auth.router, students.router, courses.router, assessments.router, ai.router, coach.router,
              opportunities.router, google.router, admin.router, projects.router, skills.router, skills.public_router,
              mindcare.router, planner.router, admin_care.router, notifications.router, teacher.router, admin_users.router,
              careers.router, billing.router, billing.admin_router,
              institutions.router, institutions.admin_router, intelligence.router, academies.router, academies.admin_router):
        app.include_router(r, prefix=s.api_prefix)
    return app


app = create_app()
