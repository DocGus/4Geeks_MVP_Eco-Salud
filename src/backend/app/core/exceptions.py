from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def _respuesta_error(
    codigo: str,
    mensaje: str,
    status_code: int,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"codigo": codigo, "mensaje": mensaje}},
        headers=headers,
    )


def _es_json_mal_formado(error: RequestValidationError) -> bool:
    return any(detalle.get("type") == "json_invalid" for detalle in error.errors())


async def manejar_error_validacion(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    if _es_json_mal_formado(error):
        return _respuesta_error(
            codigo="JSON_INVALIDO",
            mensaje="El cuerpo de la solicitud contiene JSON mal formado.",
            status_code=400,
        )

    return _respuesta_error(
        codigo="ERROR_VALIDACION",
        mensaje="La solicitud contiene datos inválidos.",
        status_code=422,
    )


def _mensaje_http_seguro(error: HTTPException) -> str:
    if error.status_code >= 500:
        return "No fue posible procesar la solicitud."
    if isinstance(error.detail, str) and error.detail.strip():
        return error.detail
    return "La solicitud no pudo procesarse."


async def manejar_error_http(_request: Request, error: HTTPException) -> JSONResponse:
    return _respuesta_error(
        codigo="ERROR_HTTP",
        mensaje=_mensaje_http_seguro(error),
        status_code=error.status_code,
        headers=error.headers,
    )


async def manejar_error_no_controlado(
    _request: Request, _error: Exception
) -> JSONResponse:
    return _respuesta_error(
        codigo="ERROR_INTERNO",
        mensaje="Ocurrió un error interno al procesar la solicitud.",
        status_code=500,
    )


def registrar_manejadores_excepciones(app: FastAPI) -> None:
    manejadores: dict[type[Exception], Callable[..., Any]] = {
        RequestValidationError: manejar_error_validacion,
        HTTPException: manejar_error_http,
        Exception: manejar_error_no_controlado,
    }
    for tipo_excepcion, manejador in manejadores.items():
        app.add_exception_handler(tipo_excepcion, manejador)
