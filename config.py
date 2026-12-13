"""Application configuration loaded from environment variables."""

import os
import secrets
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Central configuration for the Samjho Flask application."""

    # Environment detection (Vercel / Cloud Run)
    IS_VERCEL: bool = bool(os.environ.get("VERCEL"))
    IS_PRODUCTION: bool = IS_VERCEL or bool(os.environ.get("K_SERVICE"))

    # Flask session secret: never generate an ephemeral random key in production
    _ENV_SECRET_KEY: str = os.environ.get("FLASK_SECRET_KEY", "").strip()
    SECRET_KEY_CONFIGURED: bool = bool(_ENV_SECRET_KEY) or not IS_PRODUCTION
    SECRET_KEY: str = _ENV_SECRET_KEY or ("" if IS_PRODUCTION else secrets.token_hex(32))
    ENV: str = os.environ.get("FLASK_ENV", "production")
    DEBUG: bool = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    # Session security
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SESSION_COOKIE_SECURE: bool = (
        os.environ.get("SESSION_COOKIE_SECURE", "true" if IS_VERCEL else "false").lower() == "true"
    )

    # Shared temporary document storage (Upstash Redis REST API for serverless)
    UPSTASH_REDIS_REST_URL: str = os.environ.get("UPSTASH_REDIS_REST_URL", "").strip().rstrip("/")
    UPSTASH_REDIS_REST_TOKEN: str = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip()

    # Gemini API
    GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: int = int(os.environ.get("GEMINI_TIMEOUT_SECONDS", "120"))
    ENABLE_BACKGROUND_TRANSLATION: bool = os.environ.get("ENABLE_BACKGROUND_TRANSLATION", "false").lower() == "true"

    # Upload & processing limits
    MAX_UPLOAD_MB: int = int(os.environ.get("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH: int = MAX_UPLOAD_MB * 1024 * 1024
    MAX_PDF_PAGES: int = int(os.environ.get("MAX_PDF_PAGES", "30"))
    MAX_IMAGE_FILES: int = int(os.environ.get("MAX_IMAGE_FILES", "15"))
    MAX_TEXT_CHARS: int = int(os.environ.get("MAX_TEXT_CHARS", "150000"))

    # In-memory document store
    DOCUMENT_TTL_MINUTES: int = int(os.environ.get("DOCUMENT_TTL_MINUTES", "30"))
    MAX_STORED_DOCUMENTS: int = int(os.environ.get("MAX_STORED_DOCUMENTS", "100"))

    # Rate limiting (per session / IP)
    RATE_LIMIT_REQUESTS: int = int(os.environ.get("RATE_LIMIT_REQUESTS", "30"))
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))

    # Supported languages
    SUPPORTED_LANGUAGES: dict[str, str] = {
        "en": "English",
        "hi": "Hindi",
        "gu": "Gujarati",
    }

    # Sample documents directory
    BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
    SAMPLES_DIR: str = os.path.join(BASE_DIR, "samples")
