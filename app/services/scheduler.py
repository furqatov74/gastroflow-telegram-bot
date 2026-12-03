"""APScheduler background tasks (pending order reminders & daily admin digest)."""

from __future__ import annotations

import logging
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.db.repositories import get_admin_stats, list_stale_pending_orders
from app.db.session import async_session_factory

logger = logging.getLogger(__name__)


async def _remind_pending_orders(bot: Bot) -> None:
    """Alert admins if any order has been waiting in 'pending' for > 15 minutes."""
    if not settings.admin_ids:
        return
    try:
        async with async_session_factory() as session:
            stale = await list_stale_pending_orders(session, older_than_minutes=15)
        if not stale:
            return
        lines = [f"• Buyurtma #{o.id} — {o.total_amount:,} so'm ({o.phone})" for o in stale[:10]]
        text = (
            "⏰ <b>Eslatma: tasdiqlanmagan buyurtmalar bor!</b>\n\n"
            + "\n".join(lines)
            + "\n\nAdmin panel orqali statusni yangilang: /admin"
        )
        for admin_id in settings.admin_ids:
            try:
                await bot.send_message(admin_id, text)
            except Exception as exc:
                logger.warning("Admin %s ga eslatma yuborilmadi: %s", admin_id, exc)
    except Exception as exc:
        logger.error("Pending buyurtmalarni tekshirishda xatolik: %s", exc)


async def _send_daily_digest(bot: Bot) -> None:
    """Send daily statistics summary to administrators at 22:00."""
    if not settings.admin_ids:
        return
    try:
        async with async_session_factory() as session:
            stats = await get_admin_stats(session)
        text = (
            "📊 <b>Kunlik GastroFlow Hisoboti</b>\n\n"
            f"👥 Foydalanuvchilar: <b>{stats['total_users']}</b>\n"
            f"📦 Jami buyurtmalar: <b>{stats['total_orders']}</b>\n"
            f"⏳ Kutilayotganlar: <b>{stats['pending_orders']}</b>\n"
            f"💰 Umumiy tushum: <b>{stats['total_revenue']:,} so'm</b>\n"
            f"⭐️ O'rtacha baho: <b>{stats['avg_rating']}</b> ({stats['reviews_count']} ta sharh)"
        )
        for admin_id in settings.admin_ids:
            try:
                await bot.send_message(admin_id, text)
            except Exception as exc:
                logger.warning("Admin %s ga kunlik hisobot yuborilmadi: %s", admin_id, exc)
    except Exception as exc:
        logger.error("Kunlik hisobotda xatolik: %s", exc)


def create_scheduler(bot: Bot | None) -> AsyncIOScheduler:
    """Build and configure APScheduler with background jobs."""
    scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")
    if bot is not None:
        scheduler.add_job(
            _remind_pending_orders,
            trigger="interval",
            minutes=15,
            args=[bot],
            id="remind_pending_orders",
            replace_existing=True,
        )
        scheduler.add_job(
            _send_daily_digest,
            trigger="cron",
            hour=22,
            minute=0,
            args=[bot],
            id="daily_admin_digest",
            replace_existing=True,
        )
    return scheduler
