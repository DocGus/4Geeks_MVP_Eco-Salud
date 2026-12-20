from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    SesionDependencia,
    obtener_usuario_actual,
    requerir_administrador_operativo,
)
from app.models.usuarios import Usuario
from app.schemas.usuario import (
    AdministradorCrear,
    InactivacionEntrada,
    ResolucionReactivacion,
    SolicitudReactivacionCrear,
    SolicitudReactivacionRespuesta,
    UsuarioRegistro,
    UsuarioRespuesta,
    ValidacionProfesionalEntrada,
)
from app.services.usuario_service import (
    ErrorUsuario,
    crear_administrador,
    inactivar_usuario,
    listar_reactivaciones,
    registrar_usuario,
    resolver_reactivacion,
    solicitar_reactivacion,
    validar_profesional,
)

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])
AdministradorOperativo = Annotated[Usuario, Depends(requerir_administrador_operativo)]


def _convertir_error(error: ErrorUsuario) -> HTTPException:
    return HTTPException(status_code=error.estado, detail=error.mensaje)


@router.post(
    "/registro",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuario no administrativo",
)
async def registrar(datos: UsuarioRegistro, sesion: SesionDependencia) -> Usuario:
    try:
        return await registrar_usuario(sesion, datos)
    except ErrorUsuario as error:
        raise _convertir_error(error) from error


@router.post(
    "/administrador",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear administrador",
)
async def registrar_administrador(
    datos: AdministradorCrear,
    sesion: SesionDependencia,
    _administrador: AdministradorOperativo,
) -> Usuario:
    try:
        return await crear_administrador(sesion, datos)
    except ErrorUsuario as error:
        raise _convertir_error(error) from error


@router.patch(
    "/{usuario_id}/validar-profesional",
    response_model=UsuarioRespuesta,
    summary="Validar credencial profesional",
)
async def validar_credencial_profesional(
    usuario_id: UUID,
    datos: ValidacionProfesionalEntrada,
    sesion: SesionDependencia,
    administrador: AdministradorOperativo,
) -> Usuario:
    try:
        return await validar_profesional(
            sesion, usuario_id, administrador, datos.identificador_oficial
        )
    except ErrorUsuario as error:
        raise _convertir_error(error) from error


@router.patch(
    "/{usuario_id}/inactivar",
    response_model=list[UsuarioRespuesta],
    summary="Inactivar cuenta y dependientes",
)
async def inactivar(
    usuario_id: UUID,
    _datos: InactivacionEntrada,
    sesion: SesionDependencia,
    actor: Annotated[Usuario, Depends(obtener_usuario_actual)],
) -> list[Usuario]:
    objetivo = await sesion.get(Usuario, usuario_id)
    if objetivo is None:
        raise HTTPException(status_code=404, detail="El usuario no existe.")
    try:
        return await inactivar_usuario(sesion, objetivo, actor)
    except ErrorUsuario as error:
        raise _convertir_error(error) from error


@router.post(
    "/solicitar-reactivacion",
    response_model=SolicitudReactivacionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar reactivación de cuenta",
)
async def solicitar(
    datos: SolicitudReactivacionCrear,
    sesion: SesionDependencia,
    usuario: Annotated[Usuario, Depends(obtener_usuario_actual)],
) -> object:
    try:
        return await solicitar_reactivacion(sesion, usuario, datos)
    except ErrorUsuario as error:
        raise _convertir_error(error) from error


@router.get(
    "/solicitudes-reactivacion",
    response_model=list[SolicitudReactivacionRespuesta],
    summary="Listar solicitudes de reactivación",
)
async def solicitudes(
    sesion: SesionDependencia,
    _administrador: AdministradorOperativo,
) -> list[object]:
    return await listar_reactivaciones(sesion)


@router.patch(
    "/solicitudes-reactivacion/{solicitud_id}/resolver",
    response_model=SolicitudReactivacionRespuesta,
    summary="Resolver solicitud de reactivación",
)
async def resolver(
    solicitud_id: UUID,
    datos: ResolucionReactivacion,
    sesion: SesionDependencia,
    administrador: AdministradorOperativo,
) -> object:
    try:
        return await resolver_reactivacion(
            sesion, solicitud_id, administrador, datos.aprobar
        )
    except ErrorUsuario as error:
        raise _convertir_error(error) from error
