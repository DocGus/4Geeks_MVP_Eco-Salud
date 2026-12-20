import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.models.enums import EstadoVinculacion, RolUsuario
from app.models.usuarios import Usuario
from app.models.vinculaciones import VinculacionEstudiantePaciente
from app.services import vinculacion_service


def ejecutar(corutina):
    return asyncio.run(corutina)


def usuario(rol, *, activo=True):
    return Usuario(
        id=uuid4(),
        identificador_sanarte="ABCDEFG234",
        correo_electronico=f"{uuid4()}@sanarte.test",
        contrasena_hash="hash",
        primer_nombre="Nombre",
        primer_apellido="Apellido",
        fecha_nacimiento=date(1990, 1, 1),
        rol=rol,
        esta_activo=activo,
    )


class ContextoAnidado:
    async def __aenter__(self):
        return self

    async def __aexit__(self, tipo, valor, traza):
        return False


class SesionFalsa:
    def __init__(self):
        self.scalar = AsyncMock()
        self.execute = AsyncMock()
        self.get = AsyncMock()
        self.commit = AsyncMock()
        self.refresh = AsyncMock()
        self.flush = AsyncMock()
        self.add = Mock()
        self.begin_nested = Mock(return_value=ContextoAnidado())


def test_solicitar_profesional_crea_vinculacion_pendiente():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    profesional = usuario(RolUsuario.PROFESIONAL)
    sesion = SesionFalsa()
    sesion.scalar.return_value = profesional

    from app.schemas.vinculacion import VinculacionCrear

    resultado = ejecutar(
        vinculacion_service.solicitar_profesional(
            sesion,
            estudiante,
            VinculacionCrear(identificador_sanarte="ABCDEFG234"),
        )
    )

    vinculacion = sesion.add.call_args.args[0]

    assert vinculacion.estudiante_id == estudiante.id
    assert vinculacion.profesional_id == profesional.id
    assert vinculacion.estado is EstadoVinculacion.pendiente
    assert resultado["contraparte"].nombre == "Nombre Apellido"
    assert resultado["mi_rol"] is RolUsuario.ESTUDIANTE
    sesion.commit.assert_awaited_once()
    sesion.refresh.assert_awaited_once_with(vinculacion)


def test_solicitar_profesional_no_revela_destinatario_inexistente():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    sesion = SesionFalsa()
    sesion.scalar.return_value = None

    from app.schemas.vinculacion import VinculacionCrear

    with pytest.raises(vinculacion_service.ErrorVinculacion) as error:
        ejecutar(
            vinculacion_service.solicitar_profesional(
                sesion,
                estudiante,
                VinculacionCrear(identificador_sanarte="ABCDEFG234"),
            )
        )

    assert error.value.estado == 404
    sesion.add.assert_not_called()
    sesion.commit.assert_not_awaited()


def test_solicitar_estudiante_crea_vinculacion_pendiente():
    paciente = usuario(RolUsuario.PACIENTE)
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    sesion = SesionFalsa()
    sesion.scalar.return_value = estudiante

    from app.schemas.vinculacion import VinculacionCrear

    resultado = ejecutar(
        vinculacion_service.solicitar_estudiante(
            sesion,
            paciente,
            VinculacionCrear(identificador_sanarte="ABCDEFG234"),
        )
    )

    vinculacion = sesion.add.call_args.args[0]

    assert vinculacion.paciente_id == paciente.id
    assert vinculacion.estudiante_id == estudiante.id
    assert vinculacion.estado is EstadoVinculacion.pendiente
    assert resultado["mi_rol"] is RolUsuario.PACIENTE
    sesion.commit.assert_awaited_once()


def test_profesional_acepta_solicitud_de_estudiante():
    profesional = usuario(RolUsuario.PROFESIONAL)
    estudiante = usuario(RolUsuario.ESTUDIANTE)

    vinculacion = SimpleNamespace(
        id=uuid4(),
        profesional_id=profesional.id,
        estudiante_id=estudiante.id,
        estado=EstadoVinculacion.pendiente,
        fecha_solicitud=None,
        fecha_respuesta=None,
    )

    sesion = SesionFalsa()
    sesion.scalar.return_value = vinculacion
    sesion.get.return_value = estudiante

    resultado = ejecutar(
        vinculacion_service.responder_profesional_estudiante(
            sesion,
            vinculacion.id,
            profesional,
            True,
        )
    )

    assert vinculacion.estado is EstadoVinculacion.activo
    assert vinculacion.fecha_respuesta is not None
    assert resultado["mi_rol"] is RolUsuario.PROFESIONAL
    consulta = sesion.scalar.await_args.args[0]
    assert consulta._for_update_arg is not None
    sesion.commit.assert_awaited_once()


def test_estudiante_no_puede_aceptar_paciente_sin_tutor_activo():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)

    vinculacion = VinculacionEstudiantePaciente(
        id=uuid4(),
        estudiante_id=estudiante.id,
        paciente_id=paciente.id,
        estado=EstadoVinculacion.pendiente,
    )

    sesion = SesionFalsa()
    sesion.scalar.side_effect = [vinculacion, None]
    sesion.get.return_value = paciente

    with pytest.raises(vinculacion_service.ErrorVinculacion) as error:
        ejecutar(
            vinculacion_service.responder_estudiante_paciente(
                sesion,
                vinculacion.id,
                estudiante,
                True,
            )
        )

    assert error.value.estado == 400
    assert vinculacion.estado is EstadoVinculacion.pendiente
    sesion.add.assert_not_called()
    sesion.commit.assert_not_awaited()

    consulta_tutor = sesion.scalar.await_args_list[1].args[0]
    sql = str(consulta_tutor.compile(dialect=postgresql.dialect()))
    assert "usuarios.rol =" in sql


def test_profesional_rechaza_solicitud_de_estudiante():
    profesional = usuario(RolUsuario.PROFESIONAL)
    estudiante = usuario(RolUsuario.ESTUDIANTE)

    vinculacion = SimpleNamespace(
        id=uuid4(),
        profesional_id=profesional.id,
        estudiante_id=estudiante.id,
        estado=EstadoVinculacion.pendiente,
        fecha_solicitud=None,
        fecha_respuesta=None,
    )

    sesion = SesionFalsa()
    sesion.scalar.return_value = vinculacion
    sesion.get.return_value = estudiante

    resultado = ejecutar(
        vinculacion_service.responder_profesional_estudiante(
            sesion, vinculacion.id, profesional, False
        )
    )

    assert vinculacion.estado is EstadoVinculacion.rechazado
    assert vinculacion.fecha_respuesta is not None
    assert resultado["mi_rol"] is RolUsuario.PROFESIONAL
    sesion.commit.assert_awaited_once()


def test_estudiante_no_puede_responder_vinculacion_inactiva():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)

    vinculacion = SimpleNamespace(
        id=uuid4(),
        estudiante_id=estudiante.id,
        paciente_id=paciente.id,
        estado=EstadoVinculacion.pendiente,
        fecha_solicitud=None,
        fecha_respuesta=None,
    )

    paciente.esta_activo = False
    sesion = SesionFalsa()
    sesion.scalar.return_value = vinculacion
    sesion.get.return_value = paciente

    with pytest.raises(vinculacion_service.ErrorVinculacion) as error:
        ejecutar(
            vinculacion_service.responder_estudiante_paciente(
                sesion, vinculacion.id, estudiante, False
            )
        )

    assert error.value.estado == 409
    assert vinculacion.estado is EstadoVinculacion.pendiente
    sesion.commit.assert_not_awaited()


def test_cancelar_solicitud_profesional_estudiante():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    profesional = usuario(RolUsuario.PROFESIONAL)
    vinculacion = SimpleNamespace(
        id=uuid4(),
        estudiante_id=estudiante.id,
        profesional_id=uuid4(),
        estado=EstadoVinculacion.pendiente,
        fecha_solicitud=None,
        fecha_respuesta=None,
    )

    sesion = SesionFalsa()
    sesion.scalar.return_value = vinculacion
    sesion.get.return_value = profesional

    ejecutar(
        vinculacion_service.cancelar_vinculacion_profesional_estudiante(
            sesion, vinculacion.id, estudiante
        )
    )

    assert vinculacion.estado is EstadoVinculacion.cancelado
    assert vinculacion.fecha_respuesta is not None
    sesion.commit.assert_awaited_once()


def test_cancelar_solicitud_estudiante_paciente():
    paciente = usuario(RolUsuario.PACIENTE)
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    vinculacion = SimpleNamespace(
        id=uuid4(),
        paciente_id=paciente.id,
        estudiante_id=uuid4(),
        estado=EstadoVinculacion.pendiente,
        fecha_solicitud=None,
        fecha_respuesta=None,
    )

    sesion = SesionFalsa()
    sesion.scalar.return_value = vinculacion
    sesion.get.return_value = estudiante

    ejecutar(
        vinculacion_service.cancelar_vinculacion_estudiante_paciente(
            sesion, vinculacion.id, paciente
        )
    )

    assert vinculacion.estado is EstadoVinculacion.cancelado
    assert vinculacion.fecha_respuesta is not None
    sesion.commit.assert_awaited_once()
