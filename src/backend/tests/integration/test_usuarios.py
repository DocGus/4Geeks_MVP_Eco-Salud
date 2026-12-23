import pytest
from sqlalchemy import select

from app.models.enums import TipoInactivacion
from app.models.expedientes import Expediente
from app.models.usuarios import PerfilEstudiante, PerfilProfesional, Usuario


@pytest.mark.anyio
async def test_registrar_estudiante_crea_perfil(
    cliente_integracion,
    registrar_usuario,
    fabrica_sesiones_prueba,
):
    resultado = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.integracion@sanarte.test",
        "MATRICULA-001",
    )

    assert resultado["usuario"]["rol"] == "ESTUDIANTE"
    assert resultado["usuario"]["esta_activo"] is True
    assert resultado["token"]

    usuario_id = resultado["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        perfil = await sesion.scalar(
            select(PerfilEstudiante).where(
                PerfilEstudiante.usuario_id == usuario_id
            )
        )

    assert perfil is not None
    assert perfil.identificador_oficial == "MATRICULA-001"



@pytest.mark.anyio
async def test_registrar_profesional_crea_perfil(
    cliente_integracion,
    registrar_usuario,
    fabrica_sesiones_prueba,
):
    resultado = await registrar_usuario(
        "PROFESIONAL",
        "profesional.integracion@sanarte.test",
        "CEDULA-001",
    )

    assert resultado["usuario"]["rol"] == "PROFESIONAL"
    assert resultado["usuario"]["esta_activo"] is True

    usuario_id = resultado["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        perfil = await sesion.scalar(
            select(PerfilProfesional).where(
                PerfilProfesional.usuario_id == usuario_id
            )
        )

    assert perfil is not None
    assert perfil.identificador_oficial == "CEDULA-001"
    assert perfil.esta_validado is False


@pytest.mark.anyio
async def test_registrar_paciente_no_crea_perfiles_adicionales(
    cliente_integracion,
    registrar_usuario,
    fabrica_sesiones_prueba,
):
    resultado = await registrar_usuario(
        "PACIENTE",
        "paciente.integracion@sanarte.test",
    )

    assert resultado["usuario"]["rol"] == "PACIENTE"
    assert resultado["usuario"]["esta_activo"] is True

    usuario_id = resultado["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        estudiante = await sesion.scalar(
            select(PerfilEstudiante).where(
                PerfilEstudiante.usuario_id == usuario_id
            )
        )
        profesional = await sesion.scalar(
            select(PerfilProfesional).where(
                PerfilProfesional.usuario_id == usuario_id
            )
        )

    assert estudiante is None
    assert profesional is None


@pytest.mark.anyio
async def test_registro_publico_rechaza_administrador(cliente_integracion):
    respuesta = await cliente_integracion.post(
        "/api/v1/usuarios/registro",
        json={
            "correo_electronico": "admin.publico@sanarte.test",
            "contrasena": "SanArte_Test_2026",
            "primer_nombre": "Admin",
            "primer_apellido": "Publico",
            "fecha_nacimiento": "1985-01-15",
            "rol": "ADMINISTRADOR",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "ERROR_VALIDACION"


@pytest.mark.anyio
async def test_administrador_valida_profesional(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.validacion@sanarte.test",
        "CEDULA-002",
    )
    administrador = await crear_administrador()

    profesional_id = profesional["usuario"]["id"]

    respuesta = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional_id}/validar-profesional",
        json={"identificador_oficial": "CEDULA-002-VALIDADA"},
        headers=administrador["headers"],
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == profesional_id

    async with fabrica_sesiones_prueba() as sesion:
        perfil = await sesion.scalar(
            select(PerfilProfesional).where(
                PerfilProfesional.usuario_id == profesional_id
            )
        )

    assert perfil.esta_validado is True
    assert perfil.identificador_oficial == "CEDULA-002-VALIDADA"
    assert perfil.validado_por == administrador["usuario"].id
    assert perfil.fecha_validacion is not None


@pytest.mark.anyio
async def test_inactivar_profesional_inactiva_cadena_completa(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    from uuid import UUID

    from app.models.enums import EstadoVinculacion

    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.cascada@sanarte.test",
        "CEDULA-CASCADA",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.cascada@sanarte.test",
        "MATRICULA-CASCADA",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.cascada@sanarte.test",
    )

    profesional_id = profesional["usuario"]["id"]
    estudiante_id = estudiante["usuario"]["id"]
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

    inactivacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional_id}/inactivar",
        json={"motivo": "Prueba de inactivación en cascada"},
        headers=administrador["headers"],
    )

    assert inactivacion.status_code == 200
    assert len(inactivacion.json()) == 3

    async with fabrica_sesiones_prueba() as sesion:
        profesional_db = await sesion.get(Usuario, UUID(profesional_id))
        estudiante_db = await sesion.get(Usuario, UUID(estudiante_id))
        paciente_db = await sesion.get(Usuario, UUID(paciente_id))
        perfil = await sesion.get(PerfilProfesional, UUID(profesional_id))
        expediente = await sesion.scalar(
            select(Expediente).where(
                Expediente.paciente_id == UUID(paciente_id)
            )
        )

    assert profesional_db.esta_activo is False
    assert profesional_db.tipo_inactivacion == TipoInactivacion.PROPIA

    assert estudiante_db.esta_activo is False
    assert estudiante_db.tipo_inactivacion == TipoInactivacion.CONSECUENTE

    assert paciente_db.esta_activo is False
    assert paciente_db.tipo_inactivacion == TipoInactivacion.CONSECUENTE

    assert perfil.esta_validado is False
    assert perfil.validado_por is None
    assert perfil.fecha_validacion is None

    assert expediente is not None


@pytest.mark.anyio
async def test_inactivar_estudiante_inactiva_pacientes_sin_afectar_tutor(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    from uuid import UUID

    from app.models.enums import EstadoVinculacion

    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.estudiante.cascada@sanarte.test",
        "CEDULA-EST-CASCADA",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.propio.cascada@sanarte.test",
        "MATRICULA-EST-CASCADA",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.estudiante.cascada@sanarte.test",
    )

    profesional_id = profesional["usuario"]["id"]
    estudiante_id = estudiante["usuario"]["id"]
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

    inactivacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{estudiante_id}/inactivar",
        json={"motivo": "Prueba de inactivación del estudiante"},
        headers=administrador["headers"],
    )

    assert inactivacion.status_code == 200
    assert len(inactivacion.json()) == 2

    async with fabrica_sesiones_prueba() as sesion:
        profesional_db = await sesion.get(Usuario, UUID(profesional_id))
        estudiante_db = await sesion.get(Usuario, UUID(estudiante_id))
        paciente_db = await sesion.get(Usuario, UUID(paciente_id))
        perfil = await sesion.get(PerfilProfesional, UUID(profesional_id))

    assert profesional_db.esta_activo is True
    assert perfil.esta_validado is True

    assert estudiante_db.esta_activo is False
    assert estudiante_db.tipo_inactivacion == TipoInactivacion.PROPIA

    assert paciente_db.esta_activo is False
    assert paciente_db.tipo_inactivacion == TipoInactivacion.CONSECUENTE


@pytest.mark.anyio
async def test_no_permite_inactivar_al_ultimo_administrador(
    cliente_integracion,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    from uuid import UUID

    administrador = await crear_administrador()
    administrador_id = str(administrador["usuario"].id)

    respuesta = await cliente_integracion.patch(
        f"/api/v1/usuarios/{administrador_id}/inactivar",
        json={"motivo": "Prueba de protección del último administrador"},
        headers=administrador["headers"],
    )

    assert respuesta.status_code == 409
    assert "último administrador activo" in respuesta.json()["error"]["mensaje"].lower()

    async with fabrica_sesiones_prueba() as sesion:
        administrador_db = await sesion.get(Usuario, UUID(administrador_id))

    assert administrador_db.esta_activo is True
