import pytest
from sqlalchemy import select

from app.models.enums import EstadoVinculacion
from app.models.expedientes import Expediente


@pytest.mark.anyio
async def test_vinculacion_completa_crea_expediente(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.vinculacion@sanarte.test",
        "CEDULA-VINC-001",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.vinculacion@sanarte.test",
        "MATRICULA-VINC-001",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.vinculacion@sanarte.test",
    )

    profesional_id = profesional["usuario"]["id"]
    paciente_id = paciente["usuario"]["id"]

    validacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional_id}/validar-profesional",
        json={},
        headers=administrador["headers"],
    )
    assert validacion.status_code == 200

    solicitud_profesional = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json={
            "identificador_sanarte": profesional["usuario"]["identificador_sanarte"]
        },
        headers=estudiante["headers"],
    )
    assert solicitud_profesional.status_code == 201

    respuesta_profesional = await cliente_integracion.patch(
        f"/api/v1/vinculaciones/profesional-estudiante/{solicitud_profesional.json()['id']}/responder",
        json={"aceptar": True},
        headers=profesional["headers"],
    )
    assert respuesta_profesional.status_code == 200
    assert respuesta_profesional.json()["estado"] == EstadoVinculacion.activo.value

    solicitud_paciente = await cliente_integracion.post(
        "/api/v1/vinculaciones/estudiante-paciente",
        json={
            "identificador_sanarte": estudiante["usuario"]["identificador_sanarte"]
        },
        headers=paciente["headers"],
    )
    assert solicitud_paciente.status_code == 201

    respuesta_estudiante = await cliente_integracion.patch(
        f"/api/v1/vinculaciones/estudiante-paciente/{solicitud_paciente.json()['id']}/responder",
        json={"aceptar": True},
        headers=estudiante["headers"],
    )
    assert respuesta_estudiante.status_code == 200
    assert respuesta_estudiante.json()["estado"] == EstadoVinculacion.activo.value

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.scalar(
            select(Expediente).where(
                Expediente.paciente_id == paciente_id
            )
        )

    assert expediente is not None
    assert str(expediente.paciente_id) == str(paciente_id)


@pytest.mark.anyio
async def test_estudiante_sin_tutor_no_puede_aceptar_paciente(
    cliente_integracion,
    registrar_usuario,
    fabrica_sesiones_prueba,
):
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.sin.tutor@sanarte.test",
        "MATRICULA-SIN-TUTOR",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.sin.tutor@sanarte.test",
    )

    solicitud = await cliente_integracion.post(
        "/api/v1/vinculaciones/estudiante-paciente",
        json={
            "identificador_sanarte": estudiante["usuario"]["identificador_sanarte"]
        },
        headers=paciente["headers"],
    )

    assert solicitud.status_code == 201

    respuesta = await cliente_integracion.patch(
        f"/api/v1/vinculaciones/estudiante-paciente/{solicitud.json()['id']}/responder",
        json={"aceptar": True},
        headers=estudiante["headers"],
    )

    assert respuesta.status_code == 403

    paciente_id = paciente["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.scalar(
            select(Expediente).where(
                Expediente.paciente_id == paciente_id
            )
        )

    assert expediente is None


@pytest.mark.anyio
async def test_rechaza_solicitud_profesional_duplicada(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
):
    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.duplicado@sanarte.test",
        "CEDULA-DUP-001",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.duplicado@sanarte.test",
        "MATRICULA-DUP-001",
    )

    validacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional['usuario']['id']}/validar-profesional",
        json={},
        headers=administrador["headers"],
    )
    assert validacion.status_code == 200

    datos = {
        "identificador_sanarte": profesional["usuario"]["identificador_sanarte"]
    }

    primera = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json=datos,
        headers=estudiante["headers"],
    )
    assert primera.status_code == 201

    segunda = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json=datos,
        headers=estudiante["headers"],
    )

    assert segunda.status_code == 409
    assert "error" in segunda.json()


@pytest.mark.anyio
async def test_profesional_puede_rechazar_solicitud(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
):
    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.rechazo@sanarte.test",
        "CEDULA-RECHAZO-001",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.rechazo@sanarte.test",
        "MATRICULA-RECHAZO-001",
    )

    validacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional['usuario']['id']}/validar-profesional",
        json={},
        headers=administrador["headers"],
    )
    assert validacion.status_code == 200

    solicitud = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json={
            "identificador_sanarte": profesional["usuario"]["identificador_sanarte"]
        },
        headers=estudiante["headers"],
    )
    assert solicitud.status_code == 201

    respuesta = await cliente_integracion.patch(
        f"/api/v1/vinculaciones/profesional-estudiante/{solicitud.json()['id']}/responder",
        json={"aceptar": False},
        headers=profesional["headers"],
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == EstadoVinculacion.rechazado.value
    assert respuesta.json()["fecha_respuesta"] is not None


@pytest.mark.anyio
async def test_estudiante_puede_cancelar_solicitud_pendiente(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
):
    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.cancelacion@sanarte.test",
        "CEDULA-CANCEL-001",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.cancelacion@sanarte.test",
        "MATRICULA-CANCEL-001",
    )

    validacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional['usuario']['id']}/validar-profesional",
        json={},
        headers=administrador["headers"],
    )
    assert validacion.status_code == 200

    solicitud = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json={
            "identificador_sanarte": profesional["usuario"]["identificador_sanarte"]
        },
        headers=estudiante["headers"],
    )
    assert solicitud.status_code == 201

    cancelacion = await cliente_integracion.delete(
        f"/api/v1/vinculaciones/profesional-estudiante/{solicitud.json()['id']}",
        headers=estudiante["headers"],
    )

    assert cancelacion.status_code == 200
    assert cancelacion.json()["estado"] == EstadoVinculacion.cancelado.value
    assert cancelacion.json()["fecha_respuesta"] is not None


@pytest.mark.anyio
async def test_paciente_puede_cancelar_solicitud_pendiente(
    cliente_integracion,
    registrar_usuario,
):
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.cancelacion.paciente@sanarte.test",
        "MATRICULA-CANCEL-PAC",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.cancelacion@sanarte.test",
    )

    solicitud = await cliente_integracion.post(
        "/api/v1/vinculaciones/estudiante-paciente",
        json={
            "identificador_sanarte": estudiante["usuario"]["identificador_sanarte"]
        },
        headers=paciente["headers"],
    )
    assert solicitud.status_code == 201

    cancelacion = await cliente_integracion.delete(
        f"/api/v1/vinculaciones/estudiante-paciente/{solicitud.json()['id']}",
        headers=paciente["headers"],
    )

    assert cancelacion.status_code == 200
    assert cancelacion.json()["estado"] == EstadoVinculacion.cancelado.value
    assert cancelacion.json()["fecha_respuesta"] is not None
