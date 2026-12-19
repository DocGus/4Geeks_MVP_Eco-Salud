from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.exceptions import registrar_manejadores_excepciones


class EntradaPrueba(BaseModel):
    cantidad: int


def crear_app_prueba() -> FastAPI:
    aplicacion = FastAPI()
    registrar_manejadores_excepciones(aplicacion)

    @aplicacion.post("/entrada")
    async def recibir_entrada(entrada: EntradaPrueba):
        return entrada

    @aplicacion.get("/no-encontrado")
    async def recurso_no_encontrado():
        raise HTTPException(status_code=404, detail="Recurso no encontrado.")

    @aplicacion.get("/solicitud-invalida")
    async def solicitud_invalida():
        raise HTTPException(status_code=400, detail="La solicitud no es válida.")

    @aplicacion.get("/autenticacion-requerida")
    async def autenticacion_requerida():
        raise HTTPException(
            status_code=401,
            detail="Autenticación requerida.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @aplicacion.get("/error-interno")
    async def error_interno():
        raise RuntimeError("secreto interno que no debe exponerse")

    return aplicacion


def obtener_cliente() -> TestClient:
    return TestClient(crear_app_prueba(), raise_server_exceptions=False)


def assert_contrato_error(respuesta, status_code: int, codigo: str):
    assert respuesta.status_code == status_code
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"error"}
    assert set(cuerpo["error"]) == {"codigo", "mensaje"}
    assert cuerpo["error"]["codigo"] == codigo
    assert isinstance(cuerpo["error"]["mensaje"], str)


def test_tipo_invalido_devuelve_422_y_contrato_uniforme():
    with obtener_cliente() as cliente:
        respuesta = cliente.post("/entrada", json={"cantidad": "no-entero"})

    assert_contrato_error(respuesta, 422, "ERROR_VALIDACION")


def test_json_mal_formado_devuelve_400_y_contrato_uniforme():
    with obtener_cliente() as cliente:
        respuesta = cliente.post(
            "/entrada",
            content='{"cantidad":',
            headers={"Content-Type": "application/json"},
        )

    assert_contrato_error(respuesta, 400, "JSON_INVALIDO")


def test_http_exception_404_conserva_estado_y_contrato_uniforme():
    with obtener_cliente() as cliente:
        respuesta = cliente.get("/no-encontrado")

    assert_contrato_error(respuesta, 404, "ERROR_HTTP")
    assert respuesta.json()["error"]["mensaje"] == "Recurso no encontrado."


def test_http_exception_de_negocio_400_conserva_estado():
    with obtener_cliente() as cliente:
        respuesta = cliente.get("/solicitud-invalida")

    assert_contrato_error(respuesta, 400, "ERROR_HTTP")
    assert respuesta.json()["error"]["mensaje"] == "La solicitud no es válida."


def test_http_exception_conserva_cabecera_www_authenticate():
    with obtener_cliente() as cliente:
        respuesta = cliente.get("/autenticacion-requerida")

    assert_contrato_error(respuesta, 401, "ERROR_HTTP")
    assert respuesta.headers["www-authenticate"] == "Bearer"


def test_excepcion_no_controlada_devuelve_500_sin_detalles_internos():
    with obtener_cliente() as cliente:
        respuesta = cliente.get("/error-interno")

    assert_contrato_error(respuesta, 500, "ERROR_INTERNO")
    assert "secreto interno" not in respuesta.text
