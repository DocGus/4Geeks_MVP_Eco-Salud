from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SesionLocal

router = APIRouter()


@router.get(
    "/health",
    tags=["Salud"],
    summary="Comprobar el estado de la API",
    description=(
        "Verifica que la API está disponible y comprueba la conexión con PostgreSQL."
    ),
    responses={
        200: {"description": "La API y PostgreSQL están disponibles."},
        503: {"description": "PostgreSQL no está disponible."},
    },
)
async def comprobar_salud() -> JSONResponse:
    try:
        async with SesionLocal() as sesion:
            await sesion.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"estado": "error", "base_de_datos": "desconectada"},
        )

    return JSONResponse(
        status_code=200,
        content={"estado": "ok", "base_de_datos": "conectada"},
    )
