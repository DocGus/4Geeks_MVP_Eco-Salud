import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.core import dependencies
from app.core.security import hash_contrasena
from app.models.enums import EstadoSolicitud, RolUsuario, TipoInactivacion
from app.models.usuarios import SolicitudReactivacion, Usuario
from app.schemas.usuario import AdministradorCrear, SolicitudReactivacionCrear
from app.services import auth_service, usuario_service


def ejecutar(corutina):
    return asyncio.run(corutina)


def usuario(rol, *, activo=True, tipo=None):
    return Usuario(
        id=uuid4(),
        identificador_sanarte="ABCDEFG234",
        correo_electronico=f"{uuid4()}@sanarte.test",
        contrasena_hash="hash",
        primer_nombre="Nombre",
        primer_apellido="Apellido",
        fecha_nacimiento=datetime(1990, 1, 1).date(),
        rol=rol,
        esta_activo=activo,
        tipo_inactivacion=tipo,
    )


class SesionFalsa:
    def __init__(self):
        self.execute = AsyncMock()
        self.commit = AsyncMock()
        self.refresh = AsyncMock()
        self.add = Mock()
        self.get = AsyncMock()
        self.scalar = AsyncMock()
        self.scalars = AsyncMock()


def test_ultimo_administrador_se_bloquea_antes_de_contar(monkeypatch):
    administrador = usuario(RolUsuario.ADMINISTRADOR)
    sesion = SesionFalsa()
    monkeypatch.setattr(
        usuario_service,
        "_administradores_activos",
        AsyncMock(return_value=1),
    )

    with pytest.raises(usuario_service.ErrorUsuario) as error:
        ejecutar(
            usuario_service.inactivar_usuario(sesion, administrador, administrador)
        )

    assert error.value.estado == 409
    sesion.execute.assert_awaited_once()
    assert "pg_advisory_xact_lock" in str(sesion.execute.await_args.args[0])
    sesion.commit.assert_not_awaited()


def test_inactivacion_profesional_propaga_a_estudiante_y_paciente(monkeypatch):
    profesional = usuario(RolUsuario.PROFESIONAL)
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    sesion = SesionFalsa()
    sesion.get.return_value = None
    monkeypatch.setattr(
        usuario_service,
        "_dependientes_activos",
        AsyncMock(return_value=[estudiante, paciente]),
    )

    afectados = ejecutar(
        usuario_service.inactivar_usuario(sesion, profesional, profesional)
    )

    assert afectados == [profesional, estudiante, paciente]
    assert profesional.tipo_inactivacion is TipoInactivacion.PROPIA
    assert estudiante.tipo_inactivacion is TipoInactivacion.CONSECUENTE
    assert paciente.tipo_inactivacion is TipoInactivacion.CONSECUENTE
    assert not profesional.esta_activo
    assert not estudiante.esta_activo
    assert not paciente.esta_activo
    sesion.commit.assert_awaited_once()


def test_reactivacion_profesional_restaura_solo_consecuentes(monkeypatch):
    profesional = usuario(
        RolUsuario.PROFESIONAL, activo=False, tipo=TipoInactivacion.PROPIA
    )
    estudiante = usuario(
        RolUsuario.ESTUDIANTE, activo=False, tipo=TipoInactivacion.CONSECUENTE
    )
    paciente = usuario(
        RolUsuario.PACIENTE, activo=False, tipo=TipoInactivacion.CONSECUENTE
    )
    paciente_propio = usuario(
        RolUsuario.PACIENTE, activo=False, tipo=TipoInactivacion.PROPIA
    )
    solicitud = SolicitudReactivacion(
        id=uuid4(),
        usuario_id=profesional.id,
        estado=EstadoSolicitud.pendiente,
    )
    sesion = SesionFalsa()
    sesion.get.side_effect = [profesional]
    sesion.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: solicitud)
    sesion.scalars.side_effect = [
        SimpleNamespace(all=lambda: [estudiante]),
        SimpleNamespace(all=lambda: [paciente]),
    ]

    # El resultado simula las consultas SQL filtradas por CONSECUENTE.
    monkeypatch.setattr(
        usuario_service,
        "_dependientes_inactivos_consecuentes",
        AsyncMock(side_effect=[[estudiante, paciente], []]),
    )

    resultado = ejecutar(
        usuario_service.resolver_reactivacion(
            sesion, solicitud.id, usuario(RolUsuario.ADMINISTRADOR), True
        )
    )

    assert resultado.estado is EstadoSolicitud.resuelta
    assert profesional.esta_activo
    assert profesional.tipo_inactivacion is None
    assert estudiante.esta_activo and estudiante.tipo_inactivacion is None
    assert paciente.esta_activo and paciente.tipo_inactivacion is None
    assert not paciente_propio.esta_activo
    assert paciente_propio.tipo_inactivacion is TipoInactivacion.PROPIA
    sesion.commit.assert_awaited_once()


def test_reactivacion_de_estudiante_no_restaura_dependientes_si_tutor_sigue_inactivo(
    monkeypatch,
):
    estudiante = usuario(
        RolUsuario.ESTUDIANTE, activo=False, tipo=TipoInactivacion.CONSECUENTE
    )
    paciente = usuario(
        RolUsuario.PACIENTE, activo=False, tipo=TipoInactivacion.CONSECUENTE
    )
    solicitud = SolicitudReactivacion(
        id=uuid4(), usuario_id=estudiante.id, estado=EstadoSolicitud.pendiente
    )
    sesion = SesionFalsa()
    sesion.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: solicitud)
    sesion.get.side_effect = [estudiante]
    sesion.scalar.return_value = None

    resultado = ejecutar(
        usuario_service.resolver_reactivacion(
            sesion, solicitud.id, usuario(RolUsuario.ADMINISTRADOR), True
        )
    )

    assert resultado.estado is EstadoSolicitud.resuelta
    assert estudiante.esta_activo
    assert not paciente.esta_activo
    assert paciente.tipo_inactivacion is TipoInactivacion.CONSECUENTE


def test_resolver_reactivacion_bloquea_fila_y_revalida_estado():
    solicitud = SolicitudReactivacion(
        id=uuid4(),
        usuario_id=uuid4(),
        estado=EstadoSolicitud.resuelta,
    )
    sesion = SesionFalsa()
    sesion.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: solicitud)
    administrador = usuario(RolUsuario.ADMINISTRADOR)

    with pytest.raises(usuario_service.ErrorUsuario) as error:
        ejecutar(
            usuario_service.resolver_reactivacion(
                sesion, solicitud.id, administrador, True
            )
        )

    consulta = sesion.execute.await_args.args[0]
    assert consulta._for_update_arg is not None
    assert error.value.estado == 404
    sesion.get.assert_not_awaited()
    sesion.commit.assert_not_awaited()


def test_solicitud_reactivacion_es_el_unico_flujo_de_cuenta_inactiva():
    inactivo = usuario(RolUsuario.PACIENTE, activo=False, tipo=TipoInactivacion.PROPIA)
    sesion = SesionFalsa()
    sesion.scalar.return_value = None

    solicitud = ejecutar(
        usuario_service.solicitar_reactivacion(
            sesion, inactivo, SolicitudReactivacionCrear(mensaje="Solicito revisión")
        )
    )

    assert solicitud.usuario_id == inactivo.id
    assert solicitud.mensaje == "Solicito revisión"
    sesion.commit.assert_awaited_once()


def test_inactivacion_directa_de_estudiante_propaga_al_paciente(monkeypatch):
    estudiante = usuario(RolUsuario.ESTUDIANTE)
    paciente = usuario(RolUsuario.PACIENTE)
    sesion = SesionFalsa()
    monkeypatch.setattr(
        usuario_service,
        "_dependientes_activos",
        AsyncMock(return_value=[paciente]),
    )

    afectados = ejecutar(
        usuario_service.inactivar_usuario(sesion, estudiante, estudiante)
    )

    assert afectados == [estudiante, paciente]
    assert paciente.tipo_inactivacion is TipoInactivacion.CONSECUENTE
    sesion.commit.assert_awaited_once()


def test_autenticacion_de_servicio_rechaza_credencial_incorrecta():
    cuenta = usuario(RolUsuario.PACIENTE)
    cuenta.contrasena_hash = hash_contrasena("clave-correcta")
    sesion = SesionFalsa()
    sesion.scalar.return_value = cuenta

    encontrada = ejecutar(
        auth_service.autenticar_usuario(
            sesion, cuenta.correo_electronico, "clave-correcta"
        )
    )
    rechazada = ejecutar(
        auth_service.autenticar_usuario(
            sesion, cuenta.correo_electronico, "clave-incorrecta"
        )
    )

    assert encontrada is cuenta
    assert rechazada is None


def test_solo_administrador_operativo_puede_usar_dependencia_administrativa():
    administrador_inactivo = usuario(
        RolUsuario.ADMINISTRADOR, activo=False, tipo=TipoInactivacion.PROPIA
    )
    usuario_normal = usuario(RolUsuario.PACIENTE)
    sesion = SesionFalsa()

    with pytest.raises(Exception) as inactivo:
        ejecutar(
            dependencies.requerir_administrador_operativo(
                administrador_inactivo, sesion
            )
        )
    with pytest.raises(Exception) as no_admin:
        ejecutar(dependencies.requerir_administrador_operativo(usuario_normal, sesion))

    assert getattr(inactivo.value, "status_code", None) == 403
    assert getattr(no_admin.value, "status_code", None) == 403


def test_servicios_administrativos_rechazan_actor_no_operativo():
    profesional = usuario(RolUsuario.PROFESIONAL)
    no_admin = usuario(RolUsuario.PACIENTE)
    inactivo_admin = usuario(
        RolUsuario.ADMINISTRADOR, activo=False, tipo=TipoInactivacion.PROPIA
    )
    sesion = SesionFalsa()

    with pytest.raises(usuario_service.ErrorUsuario) as error_validacion:
        ejecutar(
            usuario_service.validar_profesional(sesion, profesional.id, no_admin, None)
        )
    with pytest.raises(usuario_service.ErrorUsuario) as error_reactivacion:
        ejecutar(
            usuario_service.resolver_reactivacion(sesion, uuid4(), inactivo_admin, True)
        )

    assert error_validacion.value.estado == 403
    assert error_reactivacion.value.estado == 403


def test_seed_inicial_es_idempotente_si_ya_hay_administrador():
    existente = usuario(RolUsuario.ADMINISTRADOR)
    sesion = SesionFalsa()
    sesion.scalar.return_value = existente.id
    sesion.get.return_value = existente
    datos = AdministradorCrear(
        correo_electronico="nuevo@sanarte.test",
        contrasena="una-clave-segura",
        primer_nombre="Nuevo",
        primer_apellido="Administrador",
        fecha_nacimiento=datetime(1990, 1, 1).date(),
    )

    resultado, creado = ejecutar(
        usuario_service.crear_primer_administrador(sesion, datos)
    )

    assert resultado is existente
    assert creado is False
    sesion.execute.assert_awaited_once()
    sesion.add.assert_not_called()
    sesion.commit.assert_not_awaited()


def test_busqueda_del_seed_bloquea_antes_de_consultar_si_no_existe():
    sesion = SesionFalsa()
    sesion.scalar.return_value = None

    resultado = ejecutar(usuario_service.obtener_administrador_inicial(sesion))

    assert resultado is None
    sesion.execute.assert_awaited_once()
    assert "pg_advisory_xact_lock" in str(sesion.execute.await_args.args[0])
