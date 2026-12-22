
import asyncio
from datetime import UTC, date, datetime
from uuid import uuid4

import httpx

from app.api.v1.endpoints import expedientes as endpoints
from app.core.dependencies import obtener_sesion, obtener_usuario_actual
from app.main import app
from app.models.enums import EstadoExpediente, RolUsuario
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


def respuesta_transicion():
    return {
        "id": uuid4(),
        "estado": EstadoExpediente.en_progreso,
        "actualizado_en": datetime.now(UTC),
    }


def solicitar_como(metodo, ruta, usuario, **kwargs):
    async def ejecutar_solicitud():
        app.dependency_overrides[obtener_usuario_actual] = lambda: usuario
        app.dependency_overrides[obtener_sesion] = lambda: object()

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


def test_api_listar_expedientes(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)

    monkeypatch.setattr(
        endpoints,
        "listar_expedientes",
        lambda *args: _resultado([]),
    )

    respuesta_http = solicitar_como(
        "GET",
        "/api/v1/expedientes",
        paciente,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() == []


def test_api_listar_expedientes_administrador(monkeypatch):
    administrador = crear_usuario(RolUsuario.ADMINISTRADOR)

    monkeypatch.setattr(
        endpoints,
        "listar_expedientes",
        lambda *args: _resultado([]),
    )

    respuesta_http = solicitar_como(
        "GET",
        "/api/v1/expedientes",
        administrador,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() == []


def test_api_consultar_detalle_expediente(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)
    expediente_id = uuid4()

    monkeypatch.setattr(
        endpoints,
        "obtener_expediente",
        lambda *args: _resultado(
            {
                "id": expediente_id,
                "paciente_identificador_sanarte": (
                    paciente.identificador_sanarte
                ),
                "estado": EstadoExpediente.en_progreso,
                "creado_en": datetime.now(UTC),
                "actualizado_en": datetime.now(UTC),
                "antecedente_no_patologico": None,
                "antecedente_patologico": None,
                "antecedente_familiar": None,
                "antecedente_ginecologico": None,
            }
        ),
    )

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{expediente_id}",
        paciente,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["id"] == str(expediente_id)


def test_api_iniciar_expediente(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    expediente_id = uuid4()

    monkeypatch.setattr(
        endpoints,
        "iniciar_expediente",
        lambda *args: _resultado(respuesta_transicion()),
    )

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{expediente_id}/iniciar",
        estudiante,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["estado"] == "en_progreso"


def test_api_enviar_expediente_a_revision(monkeypatch):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)

    def resultado(*args):
        respuesta = respuesta_transicion()
        respuesta["estado"] = EstadoExpediente.en_revision
        return _resultado(respuesta)

    monkeypatch.setattr(
        endpoints,
        "enviar_a_revision",
        resultado,
    )

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/enviar-revision",
        estudiante,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["estado"] == "en_revision"


def test_api_resolver_revision(monkeypatch):
    profesional = crear_usuario(RolUsuario.PROFESIONAL)

    monkeypatch.setattr(
        endpoints,
        "resolver_revision",
        lambda *args: _resultado(
            {
                "id": uuid4(),
                "estado": EstadoExpediente.aprobado,
                "actualizado_en": datetime.now(UTC),
            }
        ),
    )

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/resolver-revision",
        profesional,
        json={"aprobar": True},
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["estado"] == "aprobado"


def test_api_confirmar_expediente(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)

    monkeypatch.setattr(
        endpoints,
        "confirmar_expediente",
        lambda *args: _resultado(
            {
                "id": uuid4(),
                "estado": EstadoExpediente.confirmado,
                "actualizado_en": datetime.now(UTC),
            }
        ),
    )

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/confirmar",
        paciente,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["estado"] == "confirmado"


def test_api_solicitar_correccion(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)

    monkeypatch.setattr(
        endpoints,
        "solicitar_correccion_paciente",
        lambda *args: _resultado(respuesta_transicion()),
    )

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/solicitar-correccion",
        paciente,
        json={"motivo": "Falta información en los antecedentes."},
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["estado"] == "en_progreso"


def test_api_consultar_historial(monkeypatch):
    paciente = crear_usuario(RolUsuario.PACIENTE)

    monkeypatch.setattr(
        endpoints,
        "obtener_historial",
        lambda *args: _resultado([]),
    )

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{uuid4()}/historial",
        paciente,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() == []


def test_api_rechaza_rol_incorrecto():
    paciente = crear_usuario(RolUsuario.PACIENTE)

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/iniciar",
        paciente,
    )

    assert respuesta_http.status_code == 403


def test_api_rechaza_comentario_vacio_en_revision():
    profesional = crear_usuario(RolUsuario.PROFESIONAL)

    respuesta_http = solicitar_como(
        "POST",
        f"/api/v1/expedientes/{uuid4()}/resolver-revision",
        profesional,
        json={
            "aprobar": False,
            "comentario": "   ",
        },
    )

    assert respuesta_http.status_code == 422


async def _resultado(valor):
    return valor

def test_api_administrador_no_recibe_datos_clinicos(monkeypatch):
    administrador = crear_usuario(RolUsuario.ADMINISTRADOR)
    expediente_id = uuid4()

    monkeypatch.setattr(
        endpoints,
        "obtener_expediente",
        lambda *args: _resultado(
            {
                "id": expediente_id,
                "paciente_identificador_sanarte": "ABCDEFG234",
                "estado": EstadoExpediente.en_progreso,
            }
        ),
    )

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{expediente_id}",
        administrador,
    )

    assert respuesta_http.status_code == 200

    datos = respuesta_http.json()

    assert set(datos.keys()) == {
        "id",
        "paciente_identificador_sanarte",
        "estado",
    }

    assert "antecedente_no_patologico" not in datos
    assert "antecedente_patologico" not in datos
    assert "antecedente_familiar" not in datos
    assert "antecedente_ginecologico" not in datos
    assert "creado_en" not in datos
    assert "actualizado_en" not in datos