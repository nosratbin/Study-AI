import asyncio
import os

import sentry_sdk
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
    review,
    search,
    skills,
    students,
    teacher,
    teacher_applications,
)
from app.core.config import Settings, get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging, install_request_logging


def init_sentry(s: Settings) -> None:
    """Kept out of create_app so tests run it: an unknown option only fails here, at startup."""
    sentry_sdk.init(
        dsn=s.sentry_dsn,
        environment=s.environment,
        release=os.environ.get("VERCEL_GIT_COMMIT_SHA") or None,
        traces_sample_rate=0.1 if s.environment == "production" else 1.0,
        # Students include minors and MindCare notes are sealed: keep request bodies, cookies, locals, SQL params,
        # identity and AI prompts/replies out of Sentry. Stack traces, routes and timings are enough to debug.
        max_request_body_size="never",
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "stack_frame_variables": False,
            "database_query_data": False,
            "gen_ai": {"inputs": False, "outputs": False},
        },
    )


class App(FastAPI):
    # Vercel freezes the function as soon as it returns, which kills Sentry's background sender before it sends.
    # Flushing here runs after the response is sent and after Sentry's outermost wrapper has captured any error; with
    # nothing queued (most requests) it returns at once.
    flush_sentry = False

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            if self.flush_sentry and scope["type"] == "http":
                await asyncio.to_thread(sentry_sdk.flush, 2)


def create_app() -> FastAPI:
    s = get_settings()
    configure_logging("WARNING" if s.environment == "test" else "INFO")
    if s.sentry_dsn and s.environment != "test":
        init_sentry(s)
    app = App(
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
    app.flush_sentry = bool(os.environ.get("VERCEL") and s.sentry_dsn and s.environment != "test")
    if os.environ.get("VERCEL"):
        # Vercel imports app.main:app directly (no app.serve), and its edge sets X-Forwarded-For; the rate limiter needs the real IP.
        app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
    install_request_logging(app)
    install_error_handlers(app)

    for r in (public.router, auth.router, students.router, courses.router, assessments.router, review.router, search.router, ai.router, coach.router,
              opportunities.router, google.router, admin.router, projects.router, skills.router, skills.public_router,
              mindcare.router, planner.router, admin_care.router, notifications.router, teacher.router, admin_users.router,
              teacher_applications.router, teacher_applications.admin_router,
              careers.router, billing.router, billing.admin_router,
              institutions.router, institutions.admin_router, intelligence.router, academies.router, academies.admin_router):
        app.include_router(r, prefix=s.api_prefix)
    return app


app = create_app()
