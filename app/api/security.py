"""Telegram WebApp initData HMAC-SHA256 verification and FastAPI auth dependencies."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import User
from app.db.repositories import get_or_create_user
from app.db.session import get_session


class InitDataError(ValueError):
    """Raised when Telegram WebApp initData signature or freshness fails."""


@dataclass(frozen=True)
class TelegramWebAppUser:
    """Verified Telegram user extracted from WebApp initData."""

    id: int
    first_name: str
    last_name: str = ""
    username: str | None = None
    auth_date: int = 0

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or "Mehmon"


def check_init_data(
    init_data: str,
    bot_token: str | None = None,
    max_age_seconds: int = 86_400,
) -> TelegramWebAppUser:
    """Verify Telegram WebApp initData according to Telegram Bot API specification."""
    token = (bot_token if bot_token is not None else settings.bot_token).strip()
    if not token:
        raise InitDataError("Serverda BOT_TOKEN sozlanmagan")
    if not init_data or not init_data.strip():
        raise InitDataError("initData bo'sh")

    parsed_pairs = parse_qsl(init_data, keep_blank_values=True)
    data_map = dict(parsed_pairs)

    received_hash = data_map.pop("hash", None)
    if not received_hash:
        raise InitDataError("initData tarkibida hash yo'q")

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(data_map.items(), key=lambda kv: kv[0])
    )
    secret_key = hmac.new(
        b"WebAppData", token.encode("utf-8"), hashlib.sha256
    ).digest()
    calculated_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise InitDataError("initData imzosi noto'g'ri")

    raw_auth_date = data_map.get("auth_date")
    if not raw_auth_date or not raw_auth_date.isdigit():
        raise InitDataError("auth_date yaroqsiz")
    auth_date = int(raw_auth_date)
    if max_age_seconds > 0 and (time.time() - auth_date) > max_age_seconds:
        raise InitDataError("initData muddati eskirgan")

    raw_user = data_map.get("user")
    if not raw_user:
        raise InitDataError("initData tarkibida user ma'lumoti yo'q")

    try:
        user_payload = json.loads(raw_user)
        tg_id = int(user_payload["id"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise InitDataError("user JSON formati noto'g'ri") from exc

    return TelegramWebAppUser(
        id=tg_id,
        first_name=str(user_payload.get("first_name", "Mehmon")),
        last_name=str(user_payload.get("last_name", "")),
        username=user_payload.get("username"),
        auth_date=auth_date,
    )


async def get_verified_user(
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
    session: AsyncSession = Depends(get_session),
) -> User:
    """FastAPI dependency: verify initData header and load/create DB User."""
    if not x_telegram_init_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Telegram-Init-Data sarlavhasi talab qilinadi",
        )
    try:
        tg_user = check_init_data(x_telegram_init_data)
    except InitDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    return await get_or_create_user(
        session=session,
        telegram_id=tg_user.id,
        full_name=tg_user.full_name,
        username=tg_user.username,
        is_admin_default=(tg_user.id in settings.admin_ids),
    )


async def get_verified_admin(
    user: User = Depends(get_verified_user),
) -> User:
    """FastAPI dependency: ensure verified user is an administrator."""
    if not user.is_admin and user.telegram_id not in settings.admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faqat administratorlar uchun ruxsat berilgan",
        )
    return user
