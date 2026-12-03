"""Aiogram Bot and Dispatcher factory with routers and middlewares."""

from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo

from app.bot.handlers import (
    admin,
    catalog,
    checkout,
    common,
    external,
    orders,
    payments,
    profile,
)
from app.bot.middlewares.db import DbSessionMiddleware
from app.config import settings


def create_bot() -> Bot | None:
    """Instantiate Bot if BOT_TOKEN looks configured; returns None otherwise."""
    token = settings.bot_token
    if not token or ":" not in token or "Example" in token:
        return None
    return Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    """Create Dispatcher, register DB middleware and all routers."""
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.middleware(DbSessionMiddleware())

    dp.include_routers(
        common.router,
        admin.router,
        checkout.router,
        profile.router,
        payments.router,
        catalog.router,
        orders.router,
        external.router,
    )
    return dp


async def configure_bot_ui(bot: Bot) -> None:
    """Register slash commands and optional WebApp menu button."""
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Bosh menyu"),
            BotCommand(command="menu", description="Taomlar menyusi"),
            BotCommand(command="cart", description="Savatni ko'rish"),
            BotCommand(command="orders", description="Buyurtmalarim"),
            BotCommand(command="miniapp", description="Mini App havolasi"),
            BotCommand(command="cancel", description="Jarayonni bekor qilish"),
            BotCommand(command="admin", description="Admin panel"),
            BotCommand(command="help", description="Yordam"),
        ]
    )
    if settings.webapp_url.startswith("https://"):
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="🍽 Mini App",
                web_app=WebAppInfo(url=settings.webapp_url),
            )
        )
