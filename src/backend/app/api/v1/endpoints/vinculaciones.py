from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    SesionDependencia,
    requerir_roles,
    requerir_usuario_activo,
    requerir_usuario_operativo,
)
from app.models.enums import EstadoVinculacion, RolUsuario
from app.models.usuarios import Usuario
from app.schemas.vinculacion import (
    VinculacionCrear,
    VinculacionResponder,
    VinculacionRespuesta,
)
from app.services.vinculacion_service import (
    ErrorVinculacion,
    cancelar_vinculacion_estudiante_paciente,
    cancelar_vinculacion_profesional_estudiante,
    listar_vinculaciones_estudiante_paciente,
    listar_vinculaciones_profesional_estudiante,
    responder_estudiante_paciente,
    responder_profesional_estudiante,
    solicitar_estudiante,
    solicitar_profesional,
)

router = APIRouter(prefix="/vinculaciones", tags=["Vinculaciones"])


def _convertir_error(error: ErrorVinculacion) -> HTTPException:
    return HTTPException(status_code=error.estado, detail=error.mensaje)


@router.post(
    "/profesional-estudiante",
    response_model=VinculacionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar vinculación con un profesional",
)
async def solicitar_vinculacion_profesional(
    datos: VinculacionCrear,
    sesion: SesionDependencia,
    estudiante: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.ESTUDIANTE))
    ],
) -> dict:
    try:
        return await solicitar_profesional(sesion, estudiante, datos)
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error


@router.get(
    "/profesional-estudiante",
    response_model=list[VinculacionRespuesta],
    summary="Consultar vinculaciones entre profesionales y estudiantes",
)
async def consultar_vinculaciones_profesional(
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ESTUDIANTE,
                RolUsuario.PROFESIONAL,
            )
        ),
    ],
    estado: EstadoVinculacion | None = None,
) -> list[dict]:
    if usuario.rol is RolUsuario.PROFESIONAL:
        await requerir_usuario_operativo(usuario, sesion)

    return await listar_vinculaciones_profesional_estudiante(
        sesion, usuario, estado
    )


@router.patch(
    "/profesional-estudiante/{vinculacion_id}/responder",
    response_model=VinculacionRespuesta,
    summary="Aceptar o rechazar solicitud de estudiante",
)
async def responder_solicitud_profesional(
    vinculacion_id: UUID,
    datos: VinculacionResponder,
    sesion: SesionDependencia,
    profesional: Annotated[Usuario, Depends(requerir_usuario_operativo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PROFESIONAL))
    ],
) -> dict:
    try:
        return await responder_profesional_estudiante(
            sesion, vinculacion_id, profesional, datos.aceptar
        )
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error


@router.delete(
    "/profesional-estudiante/{vinculacion_id}",
    response_model=VinculacionRespuesta,
    summary="Cancelar solicitud de vinculación con profesional",
)
async def cancelar_solicitud_profesional(
    vinculacion_id: UUID,
    sesion: SesionDependencia,
    estudiante: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.ESTUDIANTE))
    ],
) -> dict:
    try:
        return await cancelar_vinculacion_profesional_estudiante(
            sesion, vinculacion_id, estudiante
        )
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error


@router.post(
    "/estudiante-paciente",
    response_model=VinculacionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar vinculación con un estudiante",
)
async def solicitar_vinculacion_estudiante(
    datos: VinculacionCrear,
    sesion: SesionDependencia,
    paciente: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PACIENTE))
    ],
) -> dict:
    try:
        return await solicitar_estudiante(sesion, paciente, datos)
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error


@router.get(
    "/estudiante-paciente",
    response_model=list[VinculacionRespuesta],
    summary="Consultar vinculaciones entre estudiantes y pacientes",
)
async def consultar_vinculaciones_estudiante(
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.PACIENTE,
                RolUsuario.ESTUDIANTE,
            )
        ),
    ],
    estado: EstadoVinculacion | None = None,
) -> list[dict]:
    if usuario.rol is RolUsuario.ESTUDIANTE:
        await requerir_usuario_operativo(usuario, sesion)

    return await listar_vinculaciones_estudiante_paciente(
        sesion, usuario, estado
    )


@router.patch(
    "/estudiante-paciente/{vinculacion_id}/responder",
    response_model=VinculacionRespuesta,
    summary="Aceptar o rechazar solicitud de paciente",
)
async def responder_solicitud_estudiante(
    vinculacion_id: UUID,
    datos: VinculacionResponder,
    sesion: SesionDependencia,
    estudiante: Annotated[Usuario, Depends(requerir_usuario_operativo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.ESTUDIANTE))
    ],
) -> dict:
    try:
        return await responder_estudiante_paciente(
            sesion, vinculacion_id, estudiante, datos.aceptar
        )
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error


@router.delete(
    "/estudiante-paciente/{vinculacion_id}",
    response_model=VinculacionRespuesta,
    summary="Cancelar solicitud de vinculación con estudiante",
)
async def cancelar_solicitud_estudiante(
    vinculacion_id: UUID,
    sesion: SesionDependencia,
    paciente: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PACIENTE))
    ],
) -> dict:
    try:
        return await cancelar_vinculacion_estudiante_paciente(
            sesion, vinculacion_id, paciente
        )
    except ErrorVinculacion as error:
        raise _convertir_error(error) from error
