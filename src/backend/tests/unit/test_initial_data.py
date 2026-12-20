import asyncio
from unittest.mock import AsyncMock, Mock

from app import initial_data


def ejecutar(corutina):
    return asyncio.run(corutina)


class SesionFalsa:
    def __init__(self):
        self.rollback = AsyncMock()
        self.cerrada = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, _tipo, _valor, _traza):
        self.cerrada = True


class FabricaSesiones:
    def __init__(self, *sesiones):
        self.sesiones = list(sesiones)

    def __call__(self):
        return self.sesiones.pop(0)


def test_inicializador_libera_transaccion_antes_de_pedir_datos(monkeypatch):
    primera_sesion = SesionFalsa()
    segunda_sesion = SesionFalsa()
    datos = object()
    solicitar_datos = Mock()

    def solicitar_datos_despues_de_rollback():
        assert primera_sesion.rollback.await_count == 1
        assert primera_sesion.cerrada is True
        return datos

    solicitar_datos.side_effect = solicitar_datos_despues_de_rollback
    monkeypatch.setattr(
        initial_data,
        "SesionLocal",
        FabricaSesiones(primera_sesion, segunda_sesion),
    )
    monkeypatch.setattr(
        initial_data,
        "obtener_administrador_inicial",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(initial_data, "_solicitar_datos", solicitar_datos)
    crear = AsyncMock(return_value=(object(), True))
    monkeypatch.setattr(initial_data, "crear_primer_administrador", crear)

    ejecutar(initial_data.ejecutar())

    solicitar_datos.assert_called_once_with()
    crear.assert_awaited_once_with(segunda_sesion, datos)
    assert primera_sesion.rollback.await_count == 1


def test_inicializador_existente_no_solicita_credenciales(monkeypatch, capsys):
    sesion = SesionFalsa()
    monkeypatch.setattr(initial_data, "SesionLocal", FabricaSesiones(sesion))
    monkeypatch.setattr(
        initial_data,
        "obtener_administrador_inicial",
        AsyncMock(return_value=object()),
    )
    solicitar_datos = Mock()
    monkeypatch.setattr(initial_data, "_solicitar_datos", solicitar_datos)

    ejecutar(initial_data.ejecutar())

    solicitar_datos.assert_not_called()
    assert sesion.rollback.await_count == 1
    assert "ya existe" in capsys.readouterr().out


def test_segunda_comprobacion_no_crea_duplicado_si_otra_ejecucion_gano(
    monkeypatch, capsys
):
    primera_sesion = SesionFalsa()
    segunda_sesion = SesionFalsa()
    datos = object()
    monkeypatch.setattr(
        initial_data,
        "SesionLocal",
        FabricaSesiones(primera_sesion, segunda_sesion),
    )
    monkeypatch.setattr(
        initial_data,
        "obtener_administrador_inicial",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(initial_data, "_solicitar_datos", Mock(return_value=datos))
    crear = AsyncMock(return_value=(object(), False))
    monkeypatch.setattr(initial_data, "crear_primer_administrador", crear)

    ejecutar(initial_data.ejecutar())

    crear.assert_awaited_once_with(segunda_sesion, datos)
    assert "ya existe" in capsys.readouterr().out
