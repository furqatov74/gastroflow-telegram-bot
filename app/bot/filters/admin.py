"""Admin authorization filter."""

from __future__ import annotations

from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import settings
from app.db.models import User


class IsAdmin(BaseFilter):
    """Allow update only if Telegram user is configured as admin or marked in DB."""

    async def __call__(
        self, event: TelegramObject, db_user: User | None = None
    ) -> bool:
        from_user = None
        if isinstance(event, (Message, CallbackQuery)):
            from_user = event.from_user
        if from_user is None:
            return False
        if from_user.id in settings.admin_ids:
            return True
        return bool(db_user and db_user.is_admin)
