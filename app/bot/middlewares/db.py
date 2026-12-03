"""Database session & automatic user registration middleware."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from app.config import settings
from app.db.repositories import get_or_create_user
from app.db.session import async_session_factory


class DbSessionMiddleware(BaseMiddleware):
    """Inject async SQLAlchemy `session` and `db_user` into every handler."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with async_session_factory() as session:
            data["session"] = session
            tg_user: TgUser | None = data.get("event_from_user")
            if tg_user is not None:
                data["db_user"] = await get_or_create_user(
                    session=session,
                    telegram_id=tg_user.id,
                    full_name=tg_user.full_name,
                    username=tg_user.username,
                    is_admin_default=(tg_user.id in settings.admin_ids),
                )
            else:
                data["db_user"] = None
            return await handler(event, data)
