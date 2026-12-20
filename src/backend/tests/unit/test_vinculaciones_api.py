import asyncio
from datetime import UTC, date, datetime
from uuid import uuid4

import httpx

from app.api.v1.endpoints import vinculaciones as endpoints
from app.core.dependencies import (
    obtener_sesion,
    obtener_usuario_actual,
    requerir_usuario_operativo,
)
from app.main import app
from app.models.enums import EstadoVinculacion, RolUsuario
from app.models.usuarios import Usuario


def ejecutar(corutina):
    return asyncio.run(corutina)


def crear_usuario(rol):
    return Usuario(
        id=uuid4(),
        identificador_sanarte="ABCDEFG234",
        correo_electronico=f"{uuid4()}@sanarte.test",
        contrasena_hash="hash",
        primer_nombre="Nombre",
        primer_apellido="Apellido",
        fecha_nacimiento=date(1990, 1, 1),
        rol=rol,
        esta_activo=True,
    )


def respuesta(rol):
    return {
        "id": uuid4(),
        "estado": EstadoVinculacion.pendiente,
        "fecha_solicitud": datetime.now(UTC),
        "fecha_respuesta": None,
        "contraparte": {
            "nombre": "Persona Prueba",
            "identificador_sanarte": "XYZAB23456",
        },
        "mi_rol": rol,
    }


def solicitar_como(metodo, ruta, usuario, **kwargs):
    async def ejecutar_solicitud():
        app.dependency_overrides[obtener_usuario_actual] = lambda: usuario
        app.dependency_overrides[obtener_sesion] = lambda: object()
        app.dependency_overrides[requerir_usuario_operativo] = lambda: usuario

        try:
            transporte = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transporte,
                base_url="http://testserver",
            ) as cliente:
                return await cliente.request(metodo, ruta, **kwargs)
        finally:
            app.dependency_overrides.clear()

    return ejecutar(ejecutar_solicitud())


def test_api_solicitar_vinculacion_profesional(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    monkeypatch.setattr(
        endpoints,
        "solicitar_profesional",
        lambda *args: _resultado(respuesta(RolUsuario.ESTUDIANTE)),
    )

    respuesta_http = solicitar_como(
        "POST",
        "/api/v1/vinculaciones/profesional-estudiante",
        estudiante,
        json={"identificador_sanarte": "ABCDEFG234"},
    )

    assert respuesta_http.status_code == 201
    assert respuesta_http.json()["mi_rol"] == "ESTUDIANTE"


def test_api_listar_vinculaciones_profesional_estudiante(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    monkeypatch.setattr(
        endpoints,
        "listar_vinculaciones_profesional_estudiante",
        lambda *args: _resultado([]),
    )

    respuesta_http = solicitar_como(
        "GET",
        "/api/v1/vinculaciones/profesional-estudiante",
        estudiante,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() == []


def test_api_responder_vinculacion_profesional(monkeypatch):
    profesional = crear_usuario(RolUsuario.PROFESIONAL)
    monkeypatch.setattr(
        endpoints,
        "responder_profesional_estudiante",
        lambda *args: _resultado(respuesta(RolUsuario.PROFESIONAL)),
    )

    respuesta_http = solicitar_como(
        "PATCH",
        f"/api/v1/vinculaciones/profesional-estudiante/{uuid4()}/responder",
        profesional,
        json={"aceptar": True},
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["mi_rol"] == "PROFESIONAL"


def test_api_cancelar_vinculacion_profesional(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    monkeypatch.setattr(
        endpoints,
        "cancelar_vinculacion_profesional_estudiante",
        lambda *args: _resultado(respuesta(RolUsuario.ESTUDIANTE)),
    )

    respuesta_http = solicitar_como(
        "DELETE",
        f"/api/v1/vinculaciones/profesional-estudiante/{uuid4()}",
        estudiante,
    )

    assert respuesta_http.status_code == 200


def test_api_solicitar_vinculacion_estudiante(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)
    monkeypatch.setattr(
        endpoints,
        "solicitar_estudiante",
        lambda *args: _resultado(respuesta(RolUsuario.PACIENTE)),
    )

    respuesta_http = solicitar_como(
        "POST",
        "/api/v1/vinculaciones/estudiante-paciente",
        paciente,
        json={"identificador_sanarte": "ABCDEFG234"},
    )

    assert respuesta_http.status_code == 201
    assert respuesta_http.json()["mi_rol"] == "PACIENTE"


def test_api_listar_vinculaciones_estudiante_paciente(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)
    monkeypatch.setattr(
        endpoints,
        "listar_vinculaciones_estudiante_paciente",
        lambda *args: _resultado([]),
    )

    respuesta_http = solicitar_como(
        "GET",
        "/api/v1/vinculaciones/estudiante-paciente",
        paciente,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() == []


def test_api_responder_vinculacion_estudiante(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    monkeypatch.setattr(
        endpoints,
        "responder_estudiante_paciente",
        lambda *args: _resultado(respuesta(RolUsuario.ESTUDIANTE)),
    )

    respuesta_http = solicitar_como(
        "PATCH",
        f"/api/v1/vinculaciones/estudiante-paciente/{uuid4()}/responder",
        estudiante,
        json={"aceptar": True},
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["mi_rol"] == "ESTUDIANTE"


def test_api_cancelar_vinculacion_estudiante(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)
    monkeypatch.setattr(
        endpoints,
        "cancelar_vinculacion_estudiante_paciente",
        lambda *args: _resultado(respuesta(RolUsuario.PACIENTE)),
    )

    respuesta_http = solicitar_como(
        "DELETE",
        f"/api/v1/vinculaciones/estudiante-paciente/{uuid4()}",
        paciente,
    )

    assert respuesta_http.status_code == 200


async def _resultado(valor):
    return valor
