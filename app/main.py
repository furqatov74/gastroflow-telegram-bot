"""Unified application entrypoint: FastAPI + aiogram 3 (Webhook/Polling) + APScheduler."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.bot.setup import configure_bot_ui, create_bot, create_dispatcher
from app.config import BASE_DIR, settings
from app.db.seed import seed_initial_data
from app.db.session import async_session_factory, init_db
from app.services.scheduler import create_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

WEBAPP_DIR = BASE_DIR / "webapp"


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB, seed data, start APScheduler, and start Telegram bot."""
    await init_db()
    async with async_session_factory() as session:
        seeded = await seed_initial_data(session)
        if seeded:
            logger.info("Boshlang'ich 4 kategoriya va 12 ta taom bazaga qo'shildi.")

    bot: Bot | None = create_bot()
    dp: Dispatcher | None = create_dispatcher() if bot is not None else None
    app.state.bot = bot
    app.state.dp = dp

    scheduler = create_scheduler(bot)
    scheduler.start()

    polling_task: asyncio.Task | None = None
    if bot is not None and dp is not None:
        try:
            await configure_bot_ui(bot)
            if settings.is_webhook_enabled:
                webhook_endpoint = f"{settings.webhook_url.rstrip('/')}/webhook/telegram"
                await bot.set_webhook(
                    url=webhook_endpoint,
                    secret_token=settings.webhook_secret,
                    drop_pending_updates=True,
                )
                logger.info("Telegram Webhook o'rnatildi: %s", webhook_endpoint)
            else:
                await bot.delete_webhook(drop_pending_updates=True)
                polling_task = asyncio.create_task(
                    dp.start_polling(bot, handle_signals=False)
                )
                logger.info("Telegram Bot polling rejimida ishga tushdi.")
        except Exception as exc:
            logger.error("Bot ishga tushirishda xatolik (API ishlashda davom etadi): %s", exc)
    else:
        logger.warning("BOT_TOKEN berilmagan — faqat FastAPI va Mini App ishga tushdi.")

    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        if polling_task is not None:
            polling_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await polling_task
        if bot is not None:
            if settings.is_webhook_enabled:
                with contextlib.suppress(Exception):
                    await bot.delete_webhook()
            await bot.session.close()


def create_app() -> FastAPI:
    """Construct the FastAPI application with API routes, Mini App static UI, and webhook."""
    app = FastAPI(
        title="GastroFlow Bot & Mini App API",
        version="1.0.0",
        description="Telegram Mini App backend with initData HMAC validation & PostgreSQL.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.post("/webhook/telegram", include_in_schema=False)
    async def telegram_webhook(
        request: Request,
        x_telegram_bot_api_secret_token: str | None = Header(default=None),
    ) -> dict:
        bot: Bot | None = getattr(request.app.state, "bot", None)
        dp: Dispatcher | None = getattr(request.app.state, "dp", None)
        if bot is None or dp is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Bot sozlanmagan",
            )
        if (
            settings.webhook_secret
            and x_telegram_bot_api_secret_token != settings.webhook_secret
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Webhook secret noto'g'ri",
            )
        payload = await request.json()
        update = Update.model_validate(payload, context={"bot": bot})
        await dp.feed_update(bot, update)
        return {"ok": True}

    if WEBAPP_DIR.exists():
        app.mount("/webapp", StaticFiles(directory=str(WEBAPP_DIR), html=True), name="webapp")

        @app.get("/", include_in_schema=False)
        async def root_webapp() -> FileResponse:
            return FileResponse(str(Path(WEBAPP_DIR) / "index.html"))

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.app_host, port=settings.app_port, reload=False)
