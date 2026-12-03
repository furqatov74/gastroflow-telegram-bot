"""Typed application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_admin_ids(raw: str) -> set[int]:
    """Parse comma-separated Telegram admin user IDs safely."""
    ids: set[int] = set()
    for part in raw.split(","):
        cleaned = part.strip()
        if cleaned.isdigit():
            ids.add(int(cleaned))
    return ids


def _parse_origins(raw: str) -> list[str]:
    """Parse comma-separated CORS origins."""
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return items or ["*"]


@dataclass
class Settings:
    """Centralized configuration for bot, API, database, and external services."""

    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", "").strip())
    admin_ids: set[int] = field(
        default_factory=lambda: _parse_admin_ids(os.getenv("ADMIN_IDS", ""))
    )
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", "sqlite+aiosqlite:///./gastroflow.db"
        ).strip()
    )
    app_host: str = field(default_factory=lambda: os.getenv("APP_HOST", "0.0.0.0").strip())
    app_port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8000")))
    webapp_url: str = field(
        default_factory=lambda: os.getenv("WEBAPP_URL", "http://localhost:8000/webapp").strip()
    )
    webhook_url: str = field(default_factory=lambda: os.getenv("WEBHOOK_URL", "").strip())
    webhook_secret: str = field(
        default_factory=lambda: os.getenv("WEBHOOK_SECRET", "gastroflow-webhook-secret").strip()
    )
    payment_provider_token: str = field(
        default_factory=lambda: os.getenv("PAYMENT_PROVIDER_TOKEN", "").strip()
    )
    city_lat: float = field(default_factory=lambda: float(os.getenv("CITY_LAT", "41.2995")))
    city_lon: float = field(default_factory=lambda: float(os.getenv("CITY_LON", "69.2401")))
    city_name: str = field(default_factory=lambda: os.getenv("CITY_NAME", "Toshkent").strip())
    cors_origins: list[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("CORS_ORIGINS", "*"))
    )

    @property
    def is_webhook_enabled(self) -> bool:
        """Return True when a public HTTPS webhook URL is configured."""
        return bool(self.webhook_url and self.webhook_url.startswith("https://"))


def load_settings() -> Settings:
    """Create a fresh Settings instance from the current environment."""
    return Settings()


settings = load_settings()
