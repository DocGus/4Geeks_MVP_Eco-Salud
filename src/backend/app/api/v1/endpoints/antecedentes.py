from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import (
    SesionDependencia,
    requerir_roles,
    requerir_usuario_activo,
)
from app.models.enums import RolUsuario
from app.models.usuarios import Usuario
from app.schemas.antecedentes import (
    AntecedenteFamiliarEntrada,
    AntecedenteFamiliarRespuesta,
    AntecedenteGinecologicoEntrada,
    AntecedenteGinecologicoRespuesta,
    AntecedenteNoPatologicoEntrada,
    AntecedenteNoPatologicoRespuesta,
    AntecedentePatologicoEntrada,
    AntecedentePatologicoRespuesta,
)
from app.services.antecedentes_service import (
    ErrorExpediente,
    guardar_categoria,
    obtener_categoria,
)

router = APIRouter(
    prefix="/expedientes/{expediente_id}/antecedentes",
    tags=["Antecedentes"],
)


def _convertir_error(error: ErrorExpediente) -> HTTPException:
    return HTTPException(
        status_code=error.estado,
        detail=error.mensaje,
    )


@router.get(
    "/no-patologicos",
    response_model=AntecedenteNoPatologicoRespuesta | None,
)
async def consultar_no_patologicos(
    expediente_id: UUID,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await obtener_categoria(
            sesion, expediente_id, usuario, "no_patologico"
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.put(
    "/no-patologicos",
    response_model=AntecedenteNoPatologicoRespuesta,
)
async def guardar_no_patologicos(
    expediente_id: UUID,
    datos: AntecedenteNoPatologicoEntrada,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await guardar_categoria(
            sesion, expediente_id, usuario, "no_patologico", datos
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.get(
    "/patologicos",
    response_model=AntecedentePatologicoRespuesta | None,
)
async def consultar_patologicos(
    expediente_id: UUID,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await obtener_categoria(
            sesion, expediente_id, usuario, "patologico"
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.put(
    "/patologicos",
    response_model=AntecedentePatologicoRespuesta,
)
async def guardar_patologicos(
    expediente_id: UUID,
    datos: AntecedentePatologicoEntrada,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await guardar_categoria(
            sesion, expediente_id, usuario, "patologico", datos
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.get(
    "/familiares",
    response_model=AntecedenteFamiliarRespuesta | None,
)
async def consultar_familiares(
    expediente_id: UUID,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await obtener_categoria(
            sesion, expediente_id, usuario, "familiar"
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.put(
    "/familiares",
    response_model=AntecedenteFamiliarRespuesta,
)
async def guardar_familiares(
    expediente_id: UUID,
    datos: AntecedenteFamiliarEntrada,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await guardar_categoria(
            sesion, expediente_id, usuario, "familiar", datos
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.get(
    "/ginecologicos",
    response_model=AntecedenteGinecologicoRespuesta | None,
)
async def consultar_ginecologicos(
    expediente_id: UUID,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await obtener_categoria(
            sesion, expediente_id, usuario, "ginecologico"
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.put(
    "/ginecologicos",
    response_model=AntecedenteGinecologicoRespuesta,
)
async def guardar_ginecologicos(
    expediente_id: UUID,
    datos: AntecedenteGinecologicoEntrada,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.ADMINISTRADOR,
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
):
    try:
        return await guardar_categoria(
            sesion, expediente_id, usuario, "ginecologico", datos
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error
