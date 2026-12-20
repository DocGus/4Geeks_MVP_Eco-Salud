import secrets
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_contrasena
from app.models.enums import (
    EstadoSolicitud,
    EstadoVinculacion,
    RolUsuario,
    TipoInactivacion,
)
from app.models.usuarios import (
    PerfilEstudiante,
    PerfilProfesional,
    SolicitudReactivacion,
    Usuario,
)
from app.models.vinculaciones import (
    VinculacionEstudiantePaciente,
    VinculacionProfesionalEstudiante,
)
from app.schemas.usuario import (
    AdministradorCrear,
    SolicitudReactivacionCrear,
    UsuarioRegistro,
)

ALFABETO_SANARTE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
# El bloqueo es transaccional y no requiere una tabla o migración adicional.
_BLOQUEO_ULTIMO_ADMINISTRADOR = 847231


class ErrorUsuario(Exception):
    def __init__(self, mensaje: str, estado: int = 400):
        self.mensaje = mensaje
        self.estado = estado
        super().__init__(mensaje)


def generar_identificador_sanarte() -> str:
    return "".join(secrets.choice(ALFABETO_SANARTE) for _ in range(10))


async def _crear_usuario(
    sesion: AsyncSession, datos: UsuarioRegistro | AdministradorCrear, rol: RolUsuario
) -> Usuario:
    correo = datos.correo_electronico.strip().lower()
    if await sesion.scalar(
        select(Usuario.id).where(Usuario.correo_electronico == correo)
    ):
        raise ErrorUsuario("El correo electrónico ya está registrado.", 409)

    usuario: Usuario | None = None
    for _ in range(5):
        usuario = Usuario(
            identificador_sanarte=generar_identificador_sanarte(),
            correo_electronico=correo,
            contrasena_hash=hash_contrasena(datos.contrasena),
            primer_nombre=datos.primer_nombre,
            primer_apellido=datos.primer_apellido,
            fecha_nacimiento=datos.fecha_nacimiento,
            rol=rol,
        )
        sesion.add(usuario)
        try:
            await sesion.flush()
            break
        except IntegrityError:
            await sesion.rollback()
            if await sesion.scalar(
                select(Usuario.id).where(Usuario.correo_electronico == correo)
            ):
                raise ErrorUsuario(
                    "El correo electrónico ya está registrado.", 409
                ) from None
            usuario = None
    if usuario is None:
        raise ErrorUsuario(
            "No fue posible generar un identificador SanArte único.", 409
        )

    if rol is RolUsuario.PROFESIONAL:
        sesion.add(
            PerfilProfesional(
                usuario_id=usuario.id,
                identificador_oficial=getattr(datos, "identificador_oficial", None)
                or "",
            )
        )
    elif rol is RolUsuario.ESTUDIANTE:
        sesion.add(
            PerfilEstudiante(
                usuario_id=usuario.id,
                identificador_oficial=getattr(datos, "identificador_oficial", None)
                or "",
            )
        )
    await sesion.commit()
    await sesion.refresh(usuario)
    return usuario


async def registrar_usuario(sesion: AsyncSession, datos: UsuarioRegistro) -> Usuario:
    if datos.rol is RolUsuario.ADMINISTRADOR:
        raise ErrorUsuario(
            "El rol ADMINISTRADOR no está disponible en el registro público."
        )
    return await _crear_usuario(sesion, datos, datos.rol)


async def crear_administrador(
    sesion: AsyncSession, datos: AdministradorCrear
) -> Usuario:
    return await _crear_usuario(sesion, datos, RolUsuario.ADMINISTRADOR)


async def crear_primer_administrador(
    sesion: AsyncSession, datos: AdministradorCrear
) -> tuple[Usuario, bool]:
    existente = await obtener_administrador_inicial(sesion)
    if existente:
        return existente, False
    return await crear_administrador(sesion, datos), True


async def obtener_administrador_inicial(sesion: AsyncSession) -> Usuario | None:
    """Bloquea el seed y devuelve el administrador existente, si lo hay."""
    await _bloquear_inactivacion_administradores(sesion)
    existe = await sesion.scalar(
        select(Usuario.id).where(Usuario.rol == RolUsuario.ADMINISTRADOR).limit(1)
    )
    if existe:
        return await sesion.get(Usuario, existe)
    return None


async def validar_profesional(
    sesion: AsyncSession,
    profesional_id: UUID,
    administrador: Usuario,
    identificador_oficial: str | None,
) -> Usuario:
    if (
        administrador.rol is not RolUsuario.ADMINISTRADOR
        or not administrador.esta_activo
    ):
        raise ErrorUsuario(
            "Solo un administrador operativo puede validar profesionales.", 403
        )
    profesional = await sesion.get(Usuario, profesional_id)
    if profesional is None or profesional.rol is not RolUsuario.PROFESIONAL:
        raise ErrorUsuario("El usuario objetivo no es un profesional.", 404)
    perfil = await sesion.get(PerfilProfesional, profesional.id)
    if perfil is None:
        raise ErrorUsuario("El perfil profesional no existe.", 404)
    if identificador_oficial is not None:
        perfil.identificador_oficial = identificador_oficial.strip()
    perfil.esta_validado = True
    perfil.validado_por = administrador.id
    perfil.fecha_validacion = datetime.now(UTC)
    await sesion.commit()
    await sesion.refresh(profesional)
    return profesional


async def _administradores_activos(sesion: AsyncSession) -> int:
    return int(
        await sesion.scalar(
            select(func.count(Usuario.id)).where(
                Usuario.rol == RolUsuario.ADMINISTRADOR, Usuario.esta_activo.is_(True)
            )
        )
        or 0
    )


async def _bloquear_inactivacion_administradores(sesion: AsyncSession) -> None:
    """Serializa las decisiones que pueden cambiar el último administrador activo."""
    await sesion.execute(
        select(func.pg_advisory_xact_lock(_BLOQUEO_ULTIMO_ADMINISTRADOR))
    )


async def _dependientes_activos(
    sesion: AsyncSession, usuario_id: UUID
) -> list[Usuario]:
    estudiantes = list(
        await sesion.scalars(
            select(Usuario)
            .join(
                VinculacionProfesionalEstudiante,
                VinculacionProfesionalEstudiante.estudiante_id == Usuario.id,
            )
            .where(
                VinculacionProfesionalEstudiante.profesional_id == usuario_id,
                VinculacionProfesionalEstudiante.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(True),
            )
        )
    )
    dependientes = estudiantes.copy()
    if estudiantes:
        pacientes = await sesion.scalars(
            select(Usuario)
            .join(
                VinculacionEstudiantePaciente,
                VinculacionEstudiantePaciente.paciente_id == Usuario.id,
            )
            .where(
                VinculacionEstudiantePaciente.estudiante_id.in_(
                    [e.id for e in estudiantes]
                ),
                VinculacionEstudiantePaciente.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(True),
            )
        )
        dependientes.extend(pacientes)
    elif usuario_id:
        pacientes = await sesion.scalars(
            select(Usuario)
            .join(
                VinculacionEstudiantePaciente,
                VinculacionEstudiantePaciente.paciente_id == Usuario.id,
            )
            .where(
                VinculacionEstudiantePaciente.estudiante_id == usuario_id,
                VinculacionEstudiantePaciente.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(True),
            )
        )
        dependientes.extend(pacientes)
    return dependientes


async def inactivar_usuario(
    sesion: AsyncSession, objetivo: Usuario, actor: Usuario
) -> list[Usuario]:
    if not actor.esta_activo:
        raise ErrorUsuario(
            "La cuenta no está habilitada para realizar esta operación.", 403
        )
    if objetivo.id != actor.id and actor.rol is not RolUsuario.ADMINISTRADOR:
        raise ErrorUsuario(
            "Solo el propio usuario o un administrador pueden inactivar la cuenta.", 403
        )
    if not objetivo.esta_activo:
        return [objetivo]
    if objetivo.rol is RolUsuario.ADMINISTRADOR:
        await _bloquear_inactivacion_administradores(sesion)
        if await _administradores_activos(sesion) <= 1:
            raise ErrorUsuario(
                "No se puede inactivar al último administrador activo.", 409
            )

    ahora = datetime.now(UTC)
    objetivo.esta_activo = False
    objetivo.tipo_inactivacion = TipoInactivacion.PROPIA
    objetivo.fecha_inactivacion = ahora
    afectados = [objetivo]
    if objetivo.rol is RolUsuario.PROFESIONAL:
        afectados.extend(await _dependientes_activos(sesion, objetivo.id))
        perfil = await sesion.get(PerfilProfesional, objetivo.id)
        if perfil:
            perfil.esta_validado = False
            perfil.validado_por = None
            perfil.fecha_validacion = None
    elif objetivo.rol is RolUsuario.ESTUDIANTE:
        afectados.extend(await _dependientes_activos(sesion, objetivo.id))
    for dependiente in afectados[1:]:
        dependiente.esta_activo = False
        dependiente.tipo_inactivacion = TipoInactivacion.CONSECUENTE
        dependiente.fecha_inactivacion = ahora
    await sesion.commit()
    return afectados


async def solicitar_reactivacion(
    sesion: AsyncSession, usuario: Usuario, datos: SolicitudReactivacionCrear
) -> SolicitudReactivacion:
    if usuario.esta_activo:
        raise ErrorUsuario(
            "Solo una cuenta inactiva puede solicitar reactivación.", 400
        )
    pendiente = await sesion.scalar(
        select(SolicitudReactivacion).where(
            SolicitudReactivacion.usuario_id == usuario.id,
            SolicitudReactivacion.estado == EstadoSolicitud.pendiente,
        )
    )
    if pendiente:
        raise ErrorUsuario("Ya existe una solicitud de reactivación pendiente.", 409)
    solicitud = SolicitudReactivacion(usuario_id=usuario.id, mensaje=datos.mensaje)
    sesion.add(solicitud)
    await sesion.commit()
    await sesion.refresh(solicitud)
    return solicitud


async def listar_reactivaciones(sesion: AsyncSession) -> list[SolicitudReactivacion]:
    return list(
        await sesion.scalars(
            select(SolicitudReactivacion)
            .where(SolicitudReactivacion.estado == EstadoSolicitud.pendiente)
            .order_by(SolicitudReactivacion.creado_en)
        )
    )


async def _restaurar_consecuentes(sesion: AsyncSession, usuario: Usuario) -> None:
    if usuario.rol is RolUsuario.ESTUDIANTE:
        profesional = await sesion.scalar(
            select(Usuario)
            .join(
                VinculacionProfesionalEstudiante,
                VinculacionProfesionalEstudiante.profesional_id == Usuario.id,
            )
            .where(
                VinculacionProfesionalEstudiante.estudiante_id == usuario.id,
                VinculacionProfesionalEstudiante.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(True),
            )
        )
        if profesional is None:
            return
    dependientes = await _dependientes_inactivos_consecuentes(sesion, usuario.id)
    for dependiente in dependientes:
        dependiente.esta_activo = True
        dependiente.tipo_inactivacion = None
        dependiente.fecha_inactivacion = None
        if dependiente.rol is RolUsuario.ESTUDIANTE:
            await _restaurar_consecuentes(sesion, dependiente)


async def _dependientes_inactivos_consecuentes(
    sesion: AsyncSession, usuario_id: UUID
) -> list[Usuario]:
    estudiantes = list(
        await sesion.scalars(
            select(Usuario)
            .join(
                VinculacionProfesionalEstudiante,
                VinculacionProfesionalEstudiante.estudiante_id == Usuario.id,
            )
            .where(
                VinculacionProfesionalEstudiante.profesional_id == usuario_id,
                VinculacionProfesionalEstudiante.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(False),
                Usuario.tipo_inactivacion == TipoInactivacion.CONSECUENTE,
            )
        )
    )
    if usuario_id and estudiantes:
        pacientes = list(
            await sesion.scalars(
                select(Usuario)
                .join(
                    VinculacionEstudiantePaciente,
                    VinculacionEstudiantePaciente.paciente_id == Usuario.id,
                )
                .where(
                    VinculacionEstudiantePaciente.estudiante_id.in_(
                        [e.id for e in estudiantes]
                    ),
                    VinculacionEstudiantePaciente.estado == EstadoVinculacion.activo,
                    Usuario.esta_activo.is_(False),
                    Usuario.tipo_inactivacion == TipoInactivacion.CONSECUENTE,
                )
            )
        )
        return estudiantes + pacientes
    pacientes = list(
        await sesion.scalars(
            select(Usuario)
            .join(
                VinculacionEstudiantePaciente,
                VinculacionEstudiantePaciente.paciente_id == Usuario.id,
            )
            .where(
                VinculacionEstudiantePaciente.estudiante_id == usuario_id,
                VinculacionEstudiantePaciente.estado == EstadoVinculacion.activo,
                Usuario.esta_activo.is_(False),
                Usuario.tipo_inactivacion == TipoInactivacion.CONSECUENTE,
            )
        )
    )
    return pacientes


async def resolver_reactivacion(
    sesion: AsyncSession, solicitud_id: UUID, administrador: Usuario, aprobar: bool
) -> SolicitudReactivacion:
    if (
        administrador.rol is not RolUsuario.ADMINISTRADOR
        or not administrador.esta_activo
    ):
        raise ErrorUsuario(
            "Solo un administrador operativo puede resolver solicitudes.", 403
        )
    resultado_solicitud = await sesion.execute(
        select(SolicitudReactivacion)
        .where(SolicitudReactivacion.id == solicitud_id)
        .with_for_update()
    )
    solicitud = resultado_solicitud.scalar_one_or_none()
    if solicitud is None or solicitud.estado is not EstadoSolicitud.pendiente:
        raise ErrorUsuario("La solicitud de reactivación no está disponible.", 404)
    usuario = await sesion.get(Usuario, solicitud.usuario_id)
    if usuario is None:
        raise ErrorUsuario("El usuario de la solicitud no existe.", 404)
    solicitud.estado = EstadoSolicitud.resuelta
    solicitud.resuelto_por = administrador.id
    solicitud.fecha_resolucion = datetime.now(UTC)
    if aprobar:
        usuario.esta_activo = True
        usuario.tipo_inactivacion = None
        usuario.fecha_inactivacion = None
        await _restaurar_consecuentes(sesion, usuario)
    await sesion.commit()
    await sesion.refresh(solicitud)
    return solicitud
