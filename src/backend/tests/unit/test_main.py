import asyncio
from unittest.mock import AsyncMock

from app import main


def test_crea_la_aplicacion_fastapi_con_metadatos_de_sanarte():
    assert main.app.title == "SanArte API"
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
