from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

motor: AsyncEngine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)

SesionLocal = async_sessionmaker(motor, class_=AsyncSession, expire_on_commit=False)


async def obtener_sesion() -> AsyncIterator[AsyncSession]:
    async with SesionLocal() as sesion:
        yield sesion
