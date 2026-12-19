from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import motor


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Administra el ciclo de vida del motor de base de datos existente."""
    try:
        yield
    finally:
        await motor.dispose()


app = FastAPI(
    title="SanArte API",
    description="API de SanArte para la gestión de antecedentes de salud.",
    version="0.1.0",
    lifespan=lifespan,
)
