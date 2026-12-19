from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SesionLocal

router = APIRouter()


@router.get("/health")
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
