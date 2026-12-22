
import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.models.antecedentes import (
    AntecedenteFamiliar,
    AntecedenteGinecologico,
    AntecedenteNoPatologico,
    AntecedentePatologico,
)
from app.models.enums import EstadoExpediente, RolUsuario
from app.services import expediente_service


def ejecutar(corutina):
    return asyncio.run(corutina)


def usuario(rol, *, activo=True):
    return SimpleNamespace(
        id=uuid4(),
        rol=rol,
        esta_activo=activo,
    )


def expediente(paciente_id, estado=EstadoExpediente.vacio):
    return SimpleNamespace(
        id=uuid4(),
        paciente_id=paciente_id,
        estado=estado,
        actualizado_en=None,
    )


class SesionFalsa:
    def __init__(self):
        self.scalar = AsyncMock()
        self.scalars = AsyncMock()
        self.get = AsyncMock()
        self.commit = AsyncMock()
        self.refresh = AsyncMock()
        self.add = Mock()


def test_paciente_puede_acceder_a_su_expediente():
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, paciente, registro
        )
    )

    assert resultado is True
    sesion.scalar.assert_not_awaited()


def test_paciente_no_puede_acceder_a_expediente_ajeno():
    paciente = usuario(RolUsuario.PACIENTE)
    otro_paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(otro_paciente.id)
    sesion = SesionFalsa()

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, paciente, registro
        )
    )

    assert resultado is False


def test_usuario_inactivo_no_tiene_acceso():
    paciente = usuario(RolUsuario.PACIENTE, activo=False)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, paciente, registro
        )
    )

    assert resultado is False
    sesion.scalar.assert_not_awaited()


def test_administrador_tiene_acceso_administrativo():
    administrador = usuario(RolUsuario.ADMINISTRADOR)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, administrador, registro
        )
    )

    assert resultado is True
    sesion.scalar.assert_not_awaited()


def test_iniciar_expediente_cambia_estado_y_registra_evento():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(
        paciente.id,
        EstadoExpediente.vacio,
    )
    sesion = SesionFalsa()
    sesion.scalar.return_value = registro

    resultado = ejecutar(
        expediente_service.iniciar_expediente(
            sesion,
            registro.id,
            estudiante,
        )
    )

    assert registro.estado is EstadoExpediente.en_progreso
    assert registro.actualizado_en is not None
    assert resultado["estado"] is EstadoExpediente.en_progreso

    evento = sesion.add.call_args.args[0]
    assert evento.expediente_id == registro.id
    assert evento.actor_id == estudiante.id
    assert evento.estado_origen is EstadoExpediente.vacio
    assert evento.estado_destino is EstadoExpediente.en_progreso

    sesion.commit.assert_awaited_once()
    sesion.refresh.assert_awaited()


def test_rol_incorrecto_no_puede_iniciar_expediente():
    paciente = usuario(RolUsuario.PACIENTE)
    sesion = SesionFalsa()

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.iniciar_expediente(
                sesion,
                uuid4(),
                paciente,
            )
        )

    assert error.value.estado == 403
    sesion.scalar.assert_not_awaited()
    sesion.commit.assert_not_awaited()


def test_no_se_puede_iniciar_expediente_en_estado_incorrecto():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(
        paciente.id,
        EstadoExpediente.en_progreso,
    )
    sesion = SesionFalsa()
    sesion.scalar.return_value = registro

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.iniciar_expediente(
                sesion,
                registro.id,
                estudiante,
            )
        )

    assert error.value.estado == 409
    sesion.commit.assert_not_awaited()
    sesion.add.assert_not_called()


def test_enviar_a_revision_requiere_las_cuatro_categorias():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(
        paciente.id,
        EstadoExpediente.en_progreso,
    )

    categorias = [
        AntecedenteNoPatologico(
            expediente_id=registro.id,
            no_aplica=True,
        ),
        AntecedentePatologico(
            expediente_id=registro.id,
            no_aplica=True,
        ),
        AntecedenteFamiliar(
            expediente_id=registro.id,
            no_aplica=True,
        ),
        AntecedenteGinecologico(
            expediente_id=registro.id,
            no_aplica=True,
        ),
    ]

    sesion = SesionFalsa()
    sesion.scalar.side_effect = [
        registro,
        uuid4(),
        *categorias,
    ]

    resultado = ejecutar(
        expediente_service.enviar_a_revision(
            sesion,
            registro.id,
            estudiante,
        )
    )

    assert registro.estado is EstadoExpediente.en_revision
    assert resultado["estado"] is EstadoExpediente.en_revision
    assert sesion.scalar.await_count == 6
    sesion.commit.assert_awaited_once()


def test_enviar_a_revision_rechaza_categoria_inexistente():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(
        paciente.id,
        EstadoExpediente.en_progreso,
    )

    categoria = AntecedenteNoPatologico(
        expediente_id=registro.id,
        no_aplica=True,
    )

    sesion = SesionFalsa()
    sesion.scalar.side_effect = [
        registro,
        uuid4(),
        categoria,
        None,
    ]

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.enviar_a_revision(
                sesion,
                registro.id,
                estudiante,
            )
        )

    assert error.value.estado == 409
    assert registro.estado is EstadoExpediente.en_progreso
    sesion.commit.assert_not_awaited()
    sesion.add.assert_not_called()

def test_categoria_no_aplica_se_considera_resuelta():
    categoria = AntecedenteNoPatologico(no_aplica=True)

    assert expediente_service._tiene_informacion(categoria) is True


def test_categoria_vacia_no_se_considera_resuelta():
    categoria = AntecedenteNoPatologico(no_aplica=False)

    assert expediente_service._tiene_informacion(categoria) is False


def test_profesional_debe_comentar_si_solicita_correcciones():
    profesional = usuario(RolUsuario.PROFESIONAL)
    sesion = SesionFalsa()

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.resolver_revision(
                sesion,
                uuid4(),
                profesional,
                aprobar=False,
            )
        )

    assert error.value.estado == 400
    sesion.scalar.assert_not_awaited()
    sesion.commit.assert_not_awaited()


def test_paciente_debe_indicar_motivo_de_correccion():
    paciente = usuario(RolUsuario.PACIENTE)
    sesion = SesionFalsa()

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.solicitar_correccion_paciente(
                sesion,
                uuid4(),
                paciente,
                "   ",
            )
        )

    assert error.value.estado == 400
    sesion.scalar.assert_not_awaited()
    sesion.commit.assert_not_awaited()


def test_administrador_no_puede_consultar_historial():
    administrador = usuario(RolUsuario.ADMINISTRADOR)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.get.return_value = registro

    with pytest.raises(expediente_service.ErrorExpediente) as error:
        ejecutar(
            expediente_service.obtener_historial(
                sesion,
                registro.id,
                administrador,
            )
        )

    assert error.value.estado == 403
    sesion.scalars.assert_not_awaited()


def test_historial_devuelve_eventos_en_orden():
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(
        paciente.id,
        EstadoExpediente.en_progreso,
    )

    evento = SimpleNamespace(
        id=uuid4(),
        actor_id=paciente.id,
        estado_origen=EstadoExpediente.vacio,
        estado_destino=EstadoExpediente.en_progreso,
        comentario=None,
        creado_en=date(2026, 1, 1),
    )

    resultado_consulta = SimpleNamespace(
        all=lambda: [evento]
    )

    sesion = SesionFalsa()
    sesion.get.return_value = registro
    sesion.scalars.return_value = resultado_consulta

    resultado = ejecutar(
        expediente_service.obtener_historial(
            sesion,
            registro.id,
            paciente,
        )
    )

    assert len(resultado) == 1
    assert resultado[0]["id"] == evento.id
    assert resultado[0]["actor_id"] == paciente.id
    assert resultado[0]["estado_destino"] is EstadoExpediente.en_progreso


def test_estudiante_con_vinculacion_activa_puede_acceder():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.scalar.return_value = uuid4()

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, estudiante, registro
        )
    )

    assert resultado is True
    sesion.scalar.assert_awaited_once()


def test_estudiante_sin_vinculacion_activa_no_puede_acceder():
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.scalar.return_value = None

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, estudiante, registro
        )
    )

    assert resultado is False
    sesion.scalar.assert_awaited_once()


def test_profesional_con_cadena_activa_puede_acceder():
    profesional = usuario(RolUsuario.PROFESIONAL)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.scalar.side_effect = [
        SimpleNamespace(id=uuid4()),
        uuid4(),
    ]

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, profesional, registro
        )
    )

    assert resultado is True
    assert sesion.scalar.await_count == 2


def test_profesional_sin_perfil_validado_no_puede_acceder():
    profesional = usuario(RolUsuario.PROFESIONAL)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.scalar.return_value = None

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, profesional, registro
        )
    )

    assert resultado is False
    sesion.scalar.assert_awaited_once()


def test_profesional_sin_vinculacion_activa_no_puede_acceder():
    profesional = usuario(RolUsuario.PROFESIONAL)
    paciente = usuario(RolUsuario.PACIENTE)
    registro = expediente(paciente.id)
    sesion = SesionFalsa()
    sesion.scalar.side_effect = [
        SimpleNamespace(id=uuid4()),
        None,
    ]

    resultado = ejecutar(
        expediente_service._tiene_acceso(
            sesion, profesional, registro
        )
    )

    assert resultado is False
    assert sesion.scalar.await_count == 2
