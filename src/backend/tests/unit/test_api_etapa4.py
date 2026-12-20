import asyncio

import httpx

from app.main import app


def solicitar(metodo: str, ruta: str, **kwargs) -> httpx.Response:
    async def ejecutar():
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte, base_url="http://testserver"
        ) as cliente:
            return await cliente.request(metodo, ruta, **kwargs)

    return asyncio.run(ejecutar())


def test_api_registro_rechaza_menor_sin_consultar_base_de_datos():
    respuesta = solicitar(
        "POST",
        "/api/v1/usuarios/registro",
        json={
            "correo_electronico": "menor@sanarte.test",
            "contrasena": "una-clave-segura",
            "primer_nombre": "Persona",
            "primer_apellido": "Menor",
            "fecha_nacimiento": "2015-01-01",
            "rol": "PACIENTE",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "ERROR_VALIDACION"


def test_api_sesion_actual_requiere_token():
    respuesta = solicitar("GET", "/api/v1/auth/yo")

    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "ERROR_HTTP"
    assert respuesta.headers["www-authenticate"] == "Bearer"
