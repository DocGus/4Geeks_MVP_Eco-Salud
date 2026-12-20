from collections.abc import Callable
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.security import decodificar_token_acceso
from app.db.session import obtener_sesion
from app.models.enums import EstadoVinculacion, RolUsuario
from app.models.usuarios import PerfilProfesional, Usuario
from app.models.vinculaciones import (
    VinculacionEstudiantePaciente,
    VinculacionProfesionalEstudiante,
)

esquema_bearer = HTTPBearer(auto_error=False)
SesionDependencia = Annotated[AsyncSession, Depends(obtener_sesion)]


def _error_autenticacion(mensaje: str = "Autenticación requerida.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=mensaje,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def obtener_usuario_actual(
    credenciales: Annotated[
        HTTPAuthorizationCredentials | None, Depends(esquema_bearer)
    ],
    sesion: SesionDependencia,
) -> Usuario:
    if credenciales is None or credenciales.scheme.lower() != "bearer":
        raise _error_autenticacion()
    try:
        payload = decodificar_token_acceso(credenciales.credentials)
        usuario_id = UUID(str(payload["sub"]))
    except (ValueError, KeyError, TypeError, jwt.InvalidTokenError):
        raise _error_autenticacion("Token inválido o expirado.") from None

    usuario = await sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise _error_autenticacion("Token inválido o expirado.")
    return usuario


def requerir_roles(*roles: RolUsuario | str) -> Callable:
    roles_permitidos = {
        rol.value if isinstance(rol, RolUsuario) else rol for rol in roles
    }

    async def dependencia(
        usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
    ) -> Usuario:
        if usuario.rol.value not in roles_permitidos:
            raise HTTPException(status_code=403, detail="Rol no autorizado.")
        return usuario

    return dependencia


async def requerir_usuario_activo(
    usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
) -> Usuario:
    if not usuario.esta_activo:
        raise HTTPException(
            status_code=403,
            detail="La cuenta está inactiva.",
        )
    return usuario


async def requerir_administrador_operativo(
    usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
    sesion: SesionDependencia,
) -> Usuario:
    if usuario.rol is not RolUsuario.ADMINISTRADOR:
        raise HTTPException(status_code=403, detail="Rol no autorizado.")
    return await requerir_usuario_operativo(usuario, sesion)


async def _superiores_activos(sesion: AsyncSession, usuario: Usuario) -> bool:
    if usuario.rol in {RolUsuario.PROFESIONAL, RolUsuario.ADMINISTRADOR}:
        return True
    if usuario.rol is RolUsuario.ESTUDIANTE:
        profesional = aliased(Usuario)
        consulta = select(
            exists(
                select(VinculacionProfesionalEstudiante.id)
                .join(
                    profesional,
                    profesional.id == VinculacionProfesionalEstudiante.profesional_id,
                )
                .join(PerfilProfesional, PerfilProfesional.usuario_id == profesional.id)
                .where(
                    VinculacionProfesionalEstudiante.estudiante_id == usuario.id,
                    VinculacionProfesionalEstudiante.estado == EstadoVinculacion.activo,
                    profesional.esta_activo.is_(True),
                    profesional.rol == RolUsuario.PROFESIONAL,
                    PerfilProfesional.esta_validado.is_(True),
                )
            )
        )
        return bool(await sesion.scalar(consulta))
    if usuario.rol is RolUsuario.PACIENTE:
        estudiante = aliased(Usuario)
        profesional = aliased(Usuario)
        tutor_activo = exists(
            select(VinculacionProfesionalEstudiante.id)
            .join(
                profesional,
                profesional.id == VinculacionProfesionalEstudiante.profesional_id,
            )
            .join(PerfilProfesional, PerfilProfesional.usuario_id == profesional.id)
            .where(
                VinculacionProfesionalEstudiante.estudiante_id == estudiante.id,
                VinculacionProfesionalEstudiante.estado == EstadoVinculacion.activo,
                profesional.esta_activo.is_(True),
                PerfilProfesional.esta_validado.is_(True),
            )
        )
        consulta = select(
            exists(
                select(VinculacionEstudiantePaciente.id)
                .join(
                    estudiante,
                    estudiante.id == VinculacionEstudiantePaciente.estudiante_id,
                )
                .where(
                    VinculacionEstudiantePaciente.paciente_id == usuario.id,
                    VinculacionEstudiantePaciente.estado == EstadoVinculacion.activo,
                    estudiante.esta_activo.is_(True),
                    estudiante.rol == RolUsuario.ESTUDIANTE,
                    tutor_activo,
                )
            )
        )
        return bool(await sesion.scalar(consulta))
    return False


async def requerir_usuario_operativo(
    usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
    sesion: SesionDependencia,
) -> Usuario:
    if not usuario.esta_activo or not await _superiores_activos(sesion, usuario):
        raise HTTPException(
            status_code=403,
            detail="La cuenta no está habilitada para realizar esta operación.",
        )
    if usuario.rol is RolUsuario.PROFESIONAL:
        perfil = await sesion.get(PerfilProfesional, usuario.id)
        if perfil is None or not perfil.esta_validado:
            raise HTTPException(
                status_code=403, detail="La cuenta profesional aún no está validada."
            )
    return usuario
