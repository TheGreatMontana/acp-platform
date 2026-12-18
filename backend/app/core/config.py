"""UACP Backend Configuration — strict production fail-fast validation (no weak prod defaults)."""
import os
from functools import lru_cache
from pydantic import BaseModel

_DEV_FALLBACK_SECRET = "dev-only-change-in-production-32-bytes-key!!"


class Settings(BaseModel):
    app_name: str = "UACP — University Anti-Corruption Platform"
    environment: str = os.getenv("UACP_ENV", "development")  # development | staging | production
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./uacp_dev.db")
    secret_key: str = os.getenv("UACP_SECRET_KEY", _DEV_FALLBACK_SECRET)
    encryption_key: str = os.getenv("UACP_ENCRYPTION_KEY", "")
    storage_dir: str = os.getenv("UACP_STORAGE_DIR", "./storage_private")
    max_attachment_bytes: int = int(os.getenv("UACP_MAX_ATTACHMENT_BYTES", str(10 * 1024 * 1024)))
    feature_confidential_mode: bool = os.getenv("FEATURE_CONFIDENTIAL_MODE", "false").lower() == "true"
    legal_notices_approved: bool = os.getenv("UACP_LEGAL_NOTICES_APPROVED", "false").lower() == "true"
    public_stats_min_k: int = int(os.getenv("UACP_PUBLIC_STATS_MIN_K", "5"))
    cookie_secure: bool = os.getenv("UACP_COOKIE_SECURE", "false").lower() == "true"
    cors_origins: list[str] = [
        o.strip() for o in os.getenv("UACP_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()
    ]


def validate_production_config(settings: Settings) -> None:
    """Fail fast on insecure configuration when running in production mode (SEC-02)."""
    if settings.environment != "production":
        return
    errors: list[str] = []
    if settings.secret_key == _DEV_FALLBACK_SECRET or len(settings.secret_key) < 32:
        errors.append("UACP_SECRET_KEY must be set to a strong random value (>=32 chars) in production.")
    if not settings.encryption_key:
        errors.append("UACP_ENCRYPTION_KEY (Fernet 32-byte urlsafe base64 key) is required in production.")
    if settings.database_url.startswith("sqlite"):
        errors.append("PostgreSQL DATABASE_URL is required in production (SQLite is forbidden).")
    if not settings.cookie_secure:
        errors.append("UACP_COOKIE_SECURE=true is required in production behind TLS/HTTPS.")
    if errors:
        raise RuntimeError("Production configuration validation failed:\n- " + "\n- ".join(errors))


@lru_cache
def get_settings() -> Settings:
    return Settings()
