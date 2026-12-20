from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.v1.router import router as api_v1_router
from app.core.exceptions import registrar_manejadores_excepciones
from app.db.session import motor


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Administra el ciclo de vida del motor de base de datos existente."""
    try:
        yield
    finally:
        await motor.dispose()


app = FastAPI(
    title="API de SanArte",
    description="API de SanArte para la gestión de antecedentes de salud.",
    version="0.1.0",
    openapi_tags=[
        {
            "name": "Salud",
            "description": (
                "Comprobación del estado del servidor y de la disponibilidad "
                "de PostgreSQL."
            ),
        }
    ],
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)

app.include_router(health_router)
app.include_router(api_v1_router)
registrar_manejadores_excepciones(app)
