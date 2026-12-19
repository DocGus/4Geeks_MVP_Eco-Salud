import asyncio
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app import main


def test_crea_la_aplicacion_fastapi_con_metadatos_de_sanarte():
    assert main.app.title == "API de SanArte"
    assert main.app.description == (
        "API de SanArte para la gestión de antecedentes de salud."
    )
    assert main.app.version == "0.1.0"


def test_lifespan_no_conecta_y_dispone_el_motor_al_cerrar(monkeypatch):
    disponer_motor = AsyncMock()
    motor_de_prueba = type("MotorDePrueba", (), {"dispose": disponer_motor})()
    monkeypatch.setattr(main, "motor", motor_de_prueba)

    async def ejecutar_lifespan():
        async with main.app.router.lifespan_context(main.app):
            pass

    asyncio.run(ejecutar_lifespan())

    disponer_motor.assert_awaited_once_with()


def test_origen_frontend_permitido_recibe_cabecera_cors():
    with TestClient(main.app) as cliente:
        respuesta = cliente.get(
            "/ruta-inexistente",
            headers={"Origin": "http://localhost:5173"},
        )

    assert respuesta.headers["access-control-allow-origin"] == ("http://localhost:5173")


def test_origen_no_autorizado_no_recibe_autorizacion_cors():
    with TestClient(main.app) as cliente:
        respuesta = cliente.get(
            "/ruta-inexistente",
            headers={"Origin": "http://localhost:3000"},
        )

    assert "access-control-allow-origin" not in respuesta.headers


def test_preflight_acepta_metodos_y_encabezados_configurados():
    with TestClient(main.app) as cliente:
        respuesta = cliente.options(
            "/ruta-inexistente",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "Authorization, Content-Type",
            },
        )

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == ("http://localhost:5173")
    metodos_permitidos = respuesta.headers["access-control-allow-methods"].split(", ")
    assert {"GET", "POST", "PUT", "PATCH", "DELETE"}.issubset(metodos_permitidos)
    encabezados_permitidos = {
        encabezado.lower()
        for encabezado in respuesta.headers["access-control-allow-headers"].split(", ")
    }
    assert {"authorization", "content-type"}.issubset(encabezados_permitidos)


def test_cors_conserva_metadatos_y_lifespan(monkeypatch):
    assert main.app.title == "API de SanArte"
    assert main.app.description == (
        "API de SanArte para la gestión de antecedentes de salud."
    )
    assert main.app.version == "0.1.0"

    disponer_motor = AsyncMock()
    motor_de_prueba = type("MotorDePrueba", (), {"dispose": disponer_motor})()
    monkeypatch.setattr(main, "motor", motor_de_prueba)

    async def ejecutar_lifespan():
        async with main.app.router.lifespan_context(main.app):
            pass

    asyncio.run(ejecutar_lifespan())

    disponer_motor.assert_awaited_once_with()
