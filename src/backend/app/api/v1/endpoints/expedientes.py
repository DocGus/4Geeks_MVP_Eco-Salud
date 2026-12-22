
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.dependencies import (
    SesionDependencia,
    requerir_roles,
    requerir_usuario_activo,
)
from app.models.enums import EstadoExpediente, RolUsuario
from app.models.usuarios import Usuario
from app.schemas.expediente import (
    EventoExpedienteRespuesta,
    ExpedienteAdministrativoRespuesta,
    ExpedienteDetalleRespuesta,
    ExpedienteListadoRespuesta,
    ExpedienteTransicionRespuesta,
    ResolverRevisionEntrada,
    SolicitarCorreccionEntrada,
)
from app.services.expediente_service import (
    ErrorExpediente,
    confirmar_expediente,
    enviar_a_revision,
    iniciar_expediente,
    listar_expedientes,
    obtener_expediente,
    obtener_historial,
    resolver_revision,
    solicitar_correccion_paciente,
)

router = APIRouter(prefix="/expedientes", tags=["Expedientes"])


def _convertir_error(error: ErrorExpediente) -> HTTPException:
    return HTTPException(
        status_code=error.estado,
        detail=error.mensaje,
    )


@router.get(
    "",
    response_model=(
        list[ExpedienteListadoRespuesta]
        | list[ExpedienteAdministrativoRespuesta]
    ),
    summary="Consultar expedientes accesibles",
)
async def consultar_expedientes(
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
    estado: Annotated[EstadoExpediente | None, Query()] = None,
) -> list[dict]:
    try:
        return await listar_expedientes(sesion, usuario, estado)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.get(
    "/{expediente_id}",
    response_model=(
        ExpedienteDetalleRespuesta
        | ExpedienteAdministrativoRespuesta
    ),
    summary="Consultar detalle de expediente",
)
async def consultar_expediente(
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
) -> dict:
    try:
        return await obtener_expediente(sesion, expediente_id, usuario)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.post(
    "/{expediente_id}/iniciar",
    response_model=ExpedienteTransicionRespuesta,
    summary="Iniciar captura de antecedentes",
)
async def iniciar_captura(
    expediente_id: UUID,
    sesion: SesionDependencia,
    estudiante: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.ESTUDIANTE))
    ],
) -> dict:
    try:
        return await iniciar_expediente(sesion, expediente_id, estudiante)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.post(
    "/{expediente_id}/enviar-revision",
    response_model=ExpedienteTransicionRespuesta,
    summary="Enviar expediente a revisión profesional",
)
async def enviar_revision(
    expediente_id: UUID,
    sesion: SesionDependencia,
    estudiante: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.ESTUDIANTE))
    ],
) -> dict:
    try:
        return await enviar_a_revision(sesion, expediente_id, estudiante)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.post(
    "/{expediente_id}/resolver-revision",
    response_model=ExpedienteTransicionRespuesta,
    summary="Aprobar o solicitar correcciones al expediente",
)
async def resolver_revision_profesional(
    expediente_id: UUID,
    datos: ResolverRevisionEntrada,
    sesion: SesionDependencia,
    profesional: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PROFESIONAL))
    ],
) -> dict:
    try:
        return await resolver_revision(
            sesion,
            expediente_id,
            profesional,
            datos.aprobar,
            datos.comentario,
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.post(
    "/{expediente_id}/confirmar",
    response_model=ExpedienteTransicionRespuesta,
    summary="Confirmar expediente como paciente",
)
async def confirmar(
    expediente_id: UUID,
    sesion: SesionDependencia,
    paciente: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PACIENTE))
    ],
) -> dict:
    try:
        return await confirmar_expediente(sesion, expediente_id, paciente)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.post(
    "/{expediente_id}/solicitar-correccion",
    response_model=ExpedienteTransicionRespuesta,
    summary="Solicitar correcciones al expediente",
)
async def solicitar_correccion(
    expediente_id: UUID,
    datos: SolicitarCorreccionEntrada,
    sesion: SesionDependencia,
    paciente: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario, Depends(requerir_roles(RolUsuario.PACIENTE))
    ],
) -> dict:
    try:
        return await solicitar_correccion_paciente(
            sesion,
            expediente_id,
            paciente,
            datos.motivo,
        )
    except ErrorExpediente as error:
        raise _convertir_error(error) from error


@router.get(
    "/{expediente_id}/historial",
    response_model=list[EventoExpedienteRespuesta],
    summary="Consultar historial de expediente",
)
async def consultar_historial(
    expediente_id: UUID,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(requerir_usuario_activo)],
    _rol: Annotated[
        Usuario,
        Depends(
            requerir_roles(
                RolUsuario.PROFESIONAL,
                RolUsuario.ESTUDIANTE,
                RolUsuario.PACIENTE,
            )
        ),
    ],
) -> list[dict]:
    try:
        return await obtener_historial(sesion, expediente_id, usuario)
    except ErrorExpediente as error:
        raise _convertir_error(error) from error
