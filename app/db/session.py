"""Async SQLAlchemy engine, session factory, and initialization helpers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.db.models import Base


def build_engine(database_url: str) -> AsyncEngine:
    """Create an async SQLAlchemy engine tuned for PostgreSQL or SQLite."""
    kwargs: dict = {"echo": False, "pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        kwargs.pop("pool_pre_ping", None)
    return create_async_engine(database_url, **kwargs)


engine: AsyncEngine = build_engine(settings.database_url)
async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a scoped AsyncSession."""
    async with async_session_factory() as session:
        yield session


async def init_db(target_engine: AsyncEngine | None = None) -> None:
    """Create database tables if they do not yet exist."""
    db_engine = target_engine or engine
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
