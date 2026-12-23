import pytest
from sqlalchemy import text


@pytest.mark.anyio
async def test_conexion_base_pruebas(motor_pruebas):
    async with motor_pruebas.connect() as conexion:
        base = await conexion.scalar(text("SELECT current_database()"))
        revision = await conexion.scalar(
            text("SELECT version_num FROM alembic_version")
        )

    assert base == "sanarte_test"
    assert revision == "b9f3a2c7e41d"


@pytest.mark.anyio
async def test_cliente_http_con_base_pruebas(cliente_integracion):
    respuesta = await cliente_integracion.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "estado": "ok",
        "base_de_datos": "conectada",
    }
