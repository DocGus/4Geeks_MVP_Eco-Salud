import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest

from app.api.v1.endpoints import antecedentes as endpoints
from app.core.dependencies import obtener_sesion, obtener_usuario_actual
from app.main import app
from app.models.enums import RolUsuario
from app.models.usuarios import Usuario
from app.services.antecedentes_service import ErrorExpediente


def ejecutar(corutina):
    return asyncio.run(corutina)


def crear_usuario(rol):
    from datetime import date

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


CATEGORIAS = [
    ("no-patologicos", "no_patologico", "registros_educacion"),
    ("patologicos", "patologico", "enfermedades_personales"),
    ("familiares", "familiar", "enfermedades_familiares"),
    ("ginecologicos", "ginecologico", None),
]


def respuesta_categoria(expediente_id, relacion):
    respuesta = {
        "id": uuid4(),
        "expediente_id": expediente_id,
        "no_aplica": False,
        "creado_en": datetime.now(UTC),
        "actualizado_en": datetime.now(UTC),
    }

    if relacion is not None:
        respuesta[relacion] = []

    if relacion == "registros_educacion":
        respuesta.update({
            "actividades_economicas": [],
            "registros_viajes": [],
            "actividades_fisicas": [],
        })

    if relacion == "enfermedades_personales":
        respuesta.update({
            "tiene_enfermedades_personales": False,
            "toma_medicamentos": False,
            "ha_tenido_hospitalizaciones": False,
            "ha_tenido_traumatismos": False,
            "ha_tenido_transfusiones": False,
            "medicamentos_actuales": [],
            "hospitalizaciones": [],
            "traumatismos": [],
            "transfusiones": [],
        })

    if relacion == "enfermedades_familiares":
        respuesta["otros_familiares"] = None

    return respuesta


@pytest.mark.parametrize(
    ("ruta", "categoria", "_relacion"),
    CATEGORIAS,
)
def test_api_consultar_categoria(
    monkeypatch,
    ruta,
    categoria,
    _relacion,
):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    expediente_id = uuid4()

    async def resultado(*args):
        assert args[1] == expediente_id
        assert args[3] == categoria

    monkeypatch.setattr(endpoints, "obtener_categoria", resultado)

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{expediente_id}/antecedentes/{ruta}",
        estudiante,
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json() is None


@pytest.mark.parametrize(
    ("ruta", "categoria", "relacion"),
    CATEGORIAS,
)
def test_api_guardar_categoria(
    monkeypatch,
    ruta,
    categoria,
    relacion,
):
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    expediente_id = uuid4()

    async def resultado(*args):
        assert args[1] == expediente_id
        assert args[3] == categoria
        return respuesta_categoria(expediente_id, relacion)

    monkeypatch.setattr(endpoints, "guardar_categoria", resultado)

    respuesta_http = solicitar_como(
        "PUT",
        f"/api/v1/expedientes/{expediente_id}/antecedentes/{ruta}",
        estudiante,
        json={},
    )

    assert respuesta_http.status_code == 200
    assert respuesta_http.json()["expediente_id"] == str(expediente_id)


def test_api_admin_no_puede_consultar_antecedentes(monkeypatch):
    administrador = crear_usuario(RolUsuario.ADMINISTRADOR)
    expediente_id = uuid4()

    async def resultado(*args):
        raise ErrorExpediente("Sin acceso a datos clínicos.", 403)

    monkeypatch.setattr(endpoints, "obtener_categoria", resultado)

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{expediente_id}/antecedentes/no-patologicos",
        administrador,
    )

    assert respuesta_http.status_code == 403


def test_api_admin_no_puede_guardar_antecedentes(monkeypatch):
    administrador = crear_usuario(RolUsuario.ADMINISTRADOR)
    expediente_id = uuid4()

    async def resultado(*args):
        raise ErrorExpediente("Sin acceso a datos clínicos.", 403)

    monkeypatch.setattr(endpoints, "guardar_categoria", resultado)

    respuesta_http = solicitar_como(
        "PUT",
        f"/api/v1/expedientes/{expediente_id}/antecedentes/no-patologicos",
        administrador,
        json={},
    )

    assert respuesta_http.status_code == 403


def test_api_rechaza_usuario_inactivo():
    estudiante = crear_usuario(RolUsuario.ESTUDIANTE)
    estudiante.esta_activo = False

    respuesta_http = solicitar_como(
        "GET",
        f"/api/v1/expedientes/{uuid4()}/antecedentes/no-patologicos",
        estudiante,
    )

    assert respuesta_http.status_code == 403
