from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app import main
from app.api import health


class SesionPrueba:
    def __init__(self, error: Exception | None = None):
        self.execute = AsyncMock(side_effect=error)
        self.cerrada = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, _tipo, _valor, _traza):
        self.cerrada = True


class FabricaSesionPrueba:
    def __init__(self, sesion: SesionPrueba):
        self.sesion = sesion

    def __call__(self):
        return self.sesion


def hacer_cliente(monkeypatch, sesion: SesionPrueba) -> TestClient:
    monkeypatch.setattr(health, "SesionLocal", FabricaSesionPrueba(sesion))
    return TestClient(main.app, raise_server_exceptions=False)


def test_health_con_base_de_datos_disponible_devuelve_200(monkeypatch):
    sesion = SesionPrueba()

    with hacer_cliente(monkeypatch, sesion) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "estado": "ok",
        "base_de_datos": "conectada",
    }


def test_health_con_base_de_datos_no_disponible_devuelve_503(monkeypatch):
    sesion = SesionPrueba(SQLAlchemyError("detalle interno de conexión"))

    with hacer_cliente(monkeypatch, sesion) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 503
    assert respuesta.json() == {
        "estado": "error",
        "base_de_datos": "desconectada",
    }
    assert "detalle interno" not in respuesta.text


def test_health_ejecuta_select_1(monkeypatch):
    sesion = SesionPrueba()

    with hacer_cliente(monkeypatch, sesion) as cliente:
        cliente.get("/health")

    sesion.execute.assert_awaited_once()
    sentencia = sesion.execute.await_args.args[0]
    assert str(sentencia) == "SELECT 1"


def test_health_cierra_la_sesion(monkeypatch):
    sesion = SesionPrueba()

    with hacer_cliente(monkeypatch, sesion) as cliente:
        cliente.get("/health")

    assert sesion.cerrada is True


def test_health_no_filtra_detalles_internos_de_sqlalchemy(monkeypatch):
    sesion = SesionPrueba(SQLAlchemyError("credencial o conexión privada"))

    with hacer_cliente(monkeypatch, sesion) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 503
    assert "credencial" not in respuesta.text
    assert "conexión privada" not in respuesta.text
