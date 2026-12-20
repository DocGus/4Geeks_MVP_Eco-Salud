from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoVinculacion, RolUsuario
from app.models.expedientes import Expediente
from app.models.usuarios import PerfilProfesional, Usuario
from app.models.vinculaciones import (
    VinculacionEstudiantePaciente,
    VinculacionProfesionalEstudiante,
)
from app.schemas.vinculacion import (
    ContraparteRespuesta,
    VinculacionCrear,
)


class ErrorVinculacion(Exception):
    def __init__(self, mensaje: str, estado: int = 400):
        self.mensaje = mensaje
        self.estado = estado
        super().__init__(mensaje)


def _construir_respuesta(
    vinculacion: VinculacionProfesionalEstudiante
    | VinculacionEstudiantePaciente,
    contraparte: Usuario,
    mi_rol: RolUsuario,
) -> dict:
    return {
        "id": vinculacion.id,
        "estado": vinculacion.estado,
        "fecha_solicitud": vinculacion.fecha_solicitud,
        "fecha_respuesta": vinculacion.fecha_respuesta,
        "contraparte": ContraparteRespuesta(
            nombre=f"{contraparte.primer_nombre} {contraparte.primer_apellido}",
            identificador_sanarte=contraparte.identificador_sanarte,
        ),
        "mi_rol": mi_rol,
    }


async def _buscar_destinatario(
    sesion: AsyncSession,
    identificador: str,
    rol: RolUsuario,
) -> Usuario | None:
    consulta = select(Usuario).where(
        Usuario.identificador_sanarte == identificador,
        Usuario.rol == rol,
        Usuario.esta_activo.is_(True),
    )

    if rol is RolUsuario.PROFESIONAL:
        consulta = consulta.join(
            PerfilProfesional,
            PerfilProfesional.usuario_id == Usuario.id,
        ).where(PerfilProfesional.esta_validado.is_(True))

    return await sesion.scalar(consulta)


async def _crear_vinculacion(
    sesion: AsyncSession,
    vinculacion: VinculacionProfesionalEstudiante
    | VinculacionEstudiantePaciente,
) -> None:
    try:
        async with sesion.begin_nested():
            sesion.add(vinculacion)
            await sesion.flush()
    except IntegrityError:
        raise ErrorVinculacion(
            "Ya existe una solicitud pendiente o una vinculación activa.",
            409,
        ) from None

    await sesion.commit()
    await sesion.refresh(vinculacion)


async def solicitar_profesional(
    sesion: AsyncSession,
    estudiante: Usuario,
    datos: VinculacionCrear,
) -> dict:
    profesional = await _buscar_destinatario(
        sesion,
        datos.identificador_sanarte,
        RolUsuario.PROFESIONAL,
    )

    if profesional is None:
        raise ErrorVinculacion(
            "No fue posible localizar un profesional disponible.",
            404,
        )

    if profesional.id == estudiante.id:
        raise ErrorVinculacion("No puedes vincularte contigo mismo.", 400)

    vinculacion = VinculacionProfesionalEstudiante(
        estudiante_id=estudiante.id,
        profesional_id=profesional.id,
        estado=EstadoVinculacion.pendiente,
    )

    await _crear_vinculacion(sesion, vinculacion)

    return _construir_respuesta(
        vinculacion,
        profesional,
        RolUsuario.ESTUDIANTE,
    )


async def listar_vinculaciones_profesional_estudiante(
    sesion: AsyncSession,
    usuario: Usuario,
    estado: EstadoVinculacion | None = None,
) -> list[dict]:
    if usuario.rol is RolUsuario.ESTUDIANTE:
        consulta = (
            select(VinculacionProfesionalEstudiante, Usuario)
            .join(
                Usuario,
                Usuario.id == VinculacionProfesionalEstudiante.profesional_id,
            )
            .where(
                VinculacionProfesionalEstudiante.estudiante_id == usuario.id
            )
        )
    else:
        consulta = (
            select(VinculacionProfesionalEstudiante, Usuario)
            .join(
                Usuario,
                Usuario.id == VinculacionProfesionalEstudiante.estudiante_id,
            )
            .where(
                VinculacionProfesionalEstudiante.profesional_id == usuario.id,
                VinculacionProfesionalEstudiante.estado.in_(
                    [
                        EstadoVinculacion.pendiente,
                        EstadoVinculacion.activo,
                    ]
                ),
            )
        )

    if estado is not None:
        consulta = consulta.where(
            VinculacionProfesionalEstudiante.estado == estado
        )

    consulta = consulta.order_by(
        VinculacionProfesionalEstudiante.fecha_solicitud.desc()
    )

    resultados = (await sesion.execute(consulta)).all()

    return [
        _construir_respuesta(vinculacion, contraparte, usuario.rol)
        for vinculacion, contraparte in resultados
    ]


async def solicitar_estudiante(
    sesion: AsyncSession,
    paciente: Usuario,
    datos: VinculacionCrear,
) -> dict:
    estudiante = await _buscar_destinatario(
        sesion,
        datos.identificador_sanarte,
        RolUsuario.ESTUDIANTE,
    )

    if estudiante is None:
        raise ErrorVinculacion(
            "No fue posible localizar un estudiante disponible.",
            404,
        )

    if estudiante.id == paciente.id:
        raise ErrorVinculacion("No puedes vincularte contigo mismo.", 400)

    vinculacion = VinculacionEstudiantePaciente(
        paciente_id=paciente.id,
        estudiante_id=estudiante.id,
        estado=EstadoVinculacion.pendiente,
    )

    await _crear_vinculacion(sesion, vinculacion)

    return _construir_respuesta(
        vinculacion,
        estudiante,
        RolUsuario.PACIENTE,
    )


async def listar_vinculaciones_estudiante_paciente(
    sesion: AsyncSession,
    usuario: Usuario,
    estado: EstadoVinculacion | None = None,
) -> list[dict]:
    if usuario.rol is RolUsuario.PACIENTE:
        consulta = (
            select(VinculacionEstudiantePaciente, Usuario)
            .join(
                Usuario,
                Usuario.id == VinculacionEstudiantePaciente.estudiante_id,
            )
            .where(
                VinculacionEstudiantePaciente.paciente_id == usuario.id
            )
        )
    else:
        consulta = (
            select(VinculacionEstudiantePaciente, Usuario)
            .join(
                Usuario,
                Usuario.id == VinculacionEstudiantePaciente.paciente_id,
            )
            .where(
                VinculacionEstudiantePaciente.estudiante_id == usuario.id,
                VinculacionEstudiantePaciente.estado.in_(
                    [
                        EstadoVinculacion.pendiente,
                        EstadoVinculacion.activo,
                    ]
                ),
            )
        )

    if estado is not None:
        consulta = consulta.where(
            VinculacionEstudiantePaciente.estado == estado
        )

    consulta = consulta.order_by(
        VinculacionEstudiantePaciente.fecha_solicitud.desc()
    )

    resultados = (await sesion.execute(consulta)).all()

    return [
        _construir_respuesta(vinculacion, contraparte, usuario.rol)
        for vinculacion, contraparte in resultados
    ]


async def responder_profesional_estudiante(
    sesion: AsyncSession,
    vinculacion_id: UUID,
    profesional: Usuario,
    aceptar: bool,
) -> dict:
    vinculacion = await sesion.scalar(
        select(VinculacionProfesionalEstudiante)
        .where(
            VinculacionProfesionalEstudiante.id == vinculacion_id,
            VinculacionProfesionalEstudiante.profesional_id == profesional.id,
        )
        .with_for_update()
    )

    if vinculacion is None:
        raise ErrorVinculacion("No se encontró la solicitud.", 404)

    if vinculacion.estado != EstadoVinculacion.pendiente:
        raise ErrorVinculacion("La solicitud ya fue respondida.", 409)

    estudiante = await sesion.get(Usuario, vinculacion.estudiante_id)

    if estudiante is None or not estudiante.esta_activo:
        raise ErrorVinculacion(
            "No se puede responder: el estudiante no está activo.",
            409,
        )

    vinculacion.estado = (
        EstadoVinculacion.activo
        if aceptar
        else EstadoVinculacion.rechazado
    )
    vinculacion.fecha_respuesta = datetime.now(UTC)

    await sesion.commit()
    await sesion.refresh(vinculacion)

    return _construir_respuesta(
        vinculacion,
        estudiante,
        RolUsuario.PROFESIONAL,
    )


async def responder_estudiante_paciente(
    sesion: AsyncSession,
    vinculacion_id: UUID,
    estudiante: Usuario,
    aceptar: bool,
) -> dict:
    vinculacion = await sesion.scalar(
        select(VinculacionEstudiantePaciente)
        .where(
            VinculacionEstudiantePaciente.id == vinculacion_id,
            VinculacionEstudiantePaciente.estudiante_id == estudiante.id,
        )
        .with_for_update()
    )

    if vinculacion is None:
        raise ErrorVinculacion("No se encontró la solicitud.", 404)

    if vinculacion.estado != EstadoVinculacion.pendiente:
        raise ErrorVinculacion("La solicitud ya fue respondida.", 409)

    paciente = await sesion.get(Usuario, vinculacion.paciente_id)

    if paciente is None or not paciente.esta_activo:
        raise ErrorVinculacion(
            "No se puede responder: el paciente no está activo.",
            409,
        )

    if aceptar:
        tutor_activo = await sesion.scalar(
            select(VinculacionProfesionalEstudiante.id)
            .join(
                Usuario,
                Usuario.id == VinculacionProfesionalEstudiante.profesional_id,
            )
            .join(
                PerfilProfesional,
                PerfilProfesional.usuario_id == Usuario.id,
            )
            .where(
                VinculacionProfesionalEstudiante.estudiante_id == estudiante.id,
                VinculacionProfesionalEstudiante.estado
                == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(True),
                Usuario.rol == RolUsuario.PROFESIONAL,
                PerfilProfesional.esta_validado.is_(True),
            )
            .limit(1)
        )

        if tutor_activo is None:
            raise ErrorVinculacion(
                "El estudiante necesita un profesional tutor activo y validado.",
                400,
            )

        expediente_existente = await sesion.scalar(
            select(Expediente.id).where(
                Expediente.paciente_id == paciente.id
            )
        )

        if expediente_existente is not None:
            raise ErrorVinculacion(
                "El paciente ya tiene un expediente registrado.",
                409,
            )

    try:
        async with sesion.begin_nested():
            vinculacion.estado = (
                EstadoVinculacion.activo
                if aceptar
                else EstadoVinculacion.rechazado
            )
            vinculacion.fecha_respuesta = datetime.now(UTC)

            if aceptar:
                sesion.add(Expediente(paciente_id=paciente.id))

            await sesion.flush()

    except IntegrityError:
        raise ErrorVinculacion(
            "No fue posible activar la vinculación por un conflicto de datos.",
            409,
        ) from None

    await sesion.commit()
    await sesion.refresh(vinculacion)

    return _construir_respuesta(
        vinculacion,
        paciente,
        RolUsuario.ESTUDIANTE,
    )


async def cancelar_vinculacion_profesional_estudiante(
    sesion: AsyncSession,
    vinculacion_id: UUID,
    estudiante: Usuario,
) -> dict:
    vinculacion = await sesion.scalar(
        select(VinculacionProfesionalEstudiante)
        .where(
            VinculacionProfesionalEstudiante.id == vinculacion_id,
            VinculacionProfesionalEstudiante.estudiante_id == estudiante.id,
        )
        .with_for_update()
    )

    if vinculacion is None:
        raise ErrorVinculacion("No se encontró la solicitud.", 404)

    if vinculacion.estado != EstadoVinculacion.pendiente:
        raise ErrorVinculacion(
            "Solo se pueden cancelar solicitudes pendientes.",
            409,
        )

    profesional = await sesion.get(Usuario, vinculacion.profesional_id)

    if profesional is None:
        raise ErrorVinculacion("No se encontró el profesional.", 404)

    vinculacion.estado = EstadoVinculacion.cancelado
    vinculacion.fecha_respuesta = datetime.now(UTC)

    await sesion.commit()
    await sesion.refresh(vinculacion)

    return _construir_respuesta(
        vinculacion,
        profesional,
        RolUsuario.ESTUDIANTE,
    )


async def cancelar_vinculacion_estudiante_paciente(
    sesion: AsyncSession,
    vinculacion_id: UUID,
    paciente: Usuario,
) -> dict:
    vinculacion = await sesion.scalar(
        select(VinculacionEstudiantePaciente)
        .where(
            VinculacionEstudiantePaciente.id == vinculacion_id,
            VinculacionEstudiantePaciente.paciente_id == paciente.id,
        )
        .with_for_update()
    )

    if vinculacion is None:
        raise ErrorVinculacion("No se encontró la solicitud.", 404)

    if vinculacion.estado != EstadoVinculacion.pendiente:
        raise ErrorVinculacion(
            "Solo se pueden cancelar solicitudes pendientes.",
            409,
        )

    estudiante = await sesion.get(Usuario, vinculacion.estudiante_id)

    if estudiante is None:
        raise ErrorVinculacion("No se encontró el estudiante.", 404)

    vinculacion.estado = EstadoVinculacion.cancelado
    vinculacion.fecha_respuesta = datetime.now(UTC)

    await sesion.commit()
    await sesion.refresh(vinculacion)

    return _construir_respuesta(
        vinculacion,
        estudiante,
        RolUsuario.PACIENTE,
    )
