from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables / backend/.env.

    Nothing secret has a usable default: the app refuses to start in
    production without JWT_SECRET, and features whose credentials are missing
    report themselves as "not configured" instead of failing silently.
    """

    # .env.local overrides .env when both exist (later files win).
    model_config = SettingsConfigDict(env_file=(".env", ".env.local"), env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "IccheGhuri API"
    api_prefix: str = "/api"

    database_url: str = Field(
        default="sqlite:///./dev.db",
        description="SQLAlchemy URL, e.g. postgresql+psycopg://user:pass@host/db?sslmode=require",
    )

    # Auth
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    cookie_secure: bool = False  # set true behind HTTPS

    # CORS: the web app normally calls through its own /api rewrite (same origin);
    # this list is for direct callers such as Expo web during development.
    cors_origins: list[str] = ["http://localhost:3000"]

    # Firebase (Google Sign-In). Only the project id is needed to verify ID tokens.
    firebase_project_id: str = ""

    # Sentry error monitoring for the API. Empty = off. Never on under tests.
    sentry_dsn: str = ""

    # Rate limiting (requests per window per client IP, per route group)
    rate_limit_auth_per_minute: int = 10

    # AI (Gemini). Key stays server-side only.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    # Comma-separated models tried in order when the primary is overloaded (429/503) or retired (404).
    gemini_fallback_models: str = "gemini-flash-latest,gemini-3.1-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"
    # Optional chat providers tried before (Groq) and after (Z.ai) Gemini. Each Groq model has its own free quota
    # (30 requests and 8,000 tokens a minute), so listing several stretches it. Embeddings always use Gemini.
    groq_api_key: str = ""
    groq_models: str = "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b"
    zai_api_key: str = ""
    zai_models: str = "glm-4.5-flash"
    embedding_dim: int = 768
    ai_timeout_seconds: float = 45.0
    ai_messages_per_minute: int = 12   # per user
    ai_messages_per_day: int = 200     # per user
    ai_history_messages: int = 12      # prior turns sent as context
    rag_top_k: int = 4

    # Google Workspace (Drive, Docs, Calendar): a separate server-side OAuth 2.0 web client, not Firebase.
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    # Must be registered on the OAuth client. Goes through the web app's /api proxy so cookies are same-origin.
    google_oauth_redirect_uri: str = "http://localhost:3000/api/google/callback"
    # Fernet key that encrypts Google tokens at rest. Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    google_token_key: str = ""
    # Where the browser lands after the OAuth callback.
    web_app_url: str = "http://localhost:3000"

    # Outgoing email (verification codes). Any SMTP provider works: Resend, Brevo, Cloudflare, Gmail.
    # Unset: development prints emails to the server log; production refuses password sign-up (Google still works).
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    # The From header, e.g. "IccheGhuri <no-reply@yourdomain.com>". The domain must be verified with the provider.
    smtp_from: str = ""
    # Resend's HTTPS API. Takes priority over SMTP; needed on hosts that block outbound SMTP (Railway below Pro).
    # The sender is still SMTP_FROM.
    resend_api_key: str = ""
    email_code_minutes: int = 15
    email_resend_seconds: int = 60
    # Competition guest mode: one-click Student / Teacher / Admin sign-in (services/guest.py). Unset = on everywhere
    # except production; set GUEST_ACCESS_ENABLED=true in production only while judges need it.
    guest_access_enabled: bool | None = None
    guest_student_hours: int = 24
    guest_ai_messages_per_day: int = 15  # one click makes a guest, so a script could otherwise drain the shared free AI quotas

    # Fernet key for sensitive student text at rest (MindCare journal notes, support requests).
    # Required in production. Changing it makes existing journal notes unreadable.
    data_encryption_key: str = ""

    # Payments. "test" is the built-in test gateway (no money moves, works offline). "sslcommerz" uses SSLCommerz
    # (sandbox by default): register a free sandbox store at https://developer.sslcommerz.com/registration/
    payment_provider: Literal["test", "sslcommerz"] = "test"
    sslcommerz_store_id: str = ""
    sslcommerz_store_password: str = ""
    sslcommerz_sandbox: bool = True
    # Base URL the payment gateway sends the browser back to: the web origin, whose /api proxy reaches this API.
    # Defaults to WEB_APP_URL.
    payment_callback_base_url: str = ""

    @property
    def payments_enabled(self) -> bool:
        if self.payment_provider == "sslcommerz":
            return bool(self.sslcommerz_store_id and self.sslcommerz_store_password)
        return True

    @property
    def payments_test_mode(self) -> bool:
        """True whenever no real money can move: the test gateway, or the SSLCommerz sandbox."""
        return self.payment_provider == "test" or self.sslcommerz_sandbox

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_oauth_client_id and self.google_oauth_client_secret and self.google_token_key)

    @property
    def email_enabled(self) -> bool:
        return bool((self.resend_api_key or self.smtp_host) and self.smtp_from)

    @property
    def ai_enabled(self) -> bool:
        return bool(self.gemini_api_key)

    @field_validator("database_url")
    @classmethod
    def _normalise_pg_url(cls, v: str) -> str:
        # Hosted providers hand out postgres:// or postgresql:// URLs; use the psycopg 3 driver.
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        if not v.startswith(("postgresql+psycopg://", "sqlite:")):
            raise ValueError(
                "DATABASE_URL must be a Postgres connection string (postgresql://user:password@host:port/db). "
                "For Supabase: Project Settings -> Database -> Connection string -> URI (Session pooler). "
                "The https://<project>.supabase.co project URL will not work."
            )
        return v

    @property
    def firebase_enabled(self) -> bool:
        return bool(self.firebase_project_id)

    def validate_runtime(self) -> None:
        if self.guest_access_enabled is None:
            self.guest_access_enabled = self.environment != "production"
        if self.environment == "production":
            if len(self.jwt_secret) < 32:
                raise RuntimeError("JWT_SECRET must be set (>=32 chars) in production")
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("Production requires PostgreSQL (DATABASE_URL)")
            if not self.cookie_secure:
                raise RuntimeError("Production requires COOKIE_SECURE=true (HTTPS-only auth cookies)")
            if not self.data_encryption_key:
                raise RuntimeError("Production requires DATA_ENCRYPTION_KEY (encrypts MindCare notes)")
        if self.data_encryption_key:
            from cryptography.fernet import Fernet

            try:
                Fernet(self.data_encryption_key.encode())
            except ValueError as e:
                raise RuntimeError("DATA_ENCRYPTION_KEY is not a valid Fernet key (see the command in .env.example)") from e
        if not self.jwt_secret:
            if self.environment == "production":
                raise RuntimeError("JWT_SECRET missing")
            # Development/test only: an ephemeral secret, so sessions reset on restart.
            import secrets

            self.jwt_secret = secrets.token_urlsafe(48)


@lru_cache
def get_settings() -> Settings:
    from pydantic import ValidationError

    try:
        s = Settings()
    except ValidationError as e:
        # Re-raise without input values so connection strings / secrets never reach logs.
        msgs = "; ".join(f"{'.'.join(map(str, err['loc'])).upper()}: {err['msg']}" for err in e.errors())
        raise RuntimeError(f"Invalid configuration: {msgs}") from None
    s.validate_runtime()
    return s
