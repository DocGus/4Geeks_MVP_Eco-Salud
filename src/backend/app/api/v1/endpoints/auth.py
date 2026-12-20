from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.dependencies import requerir_usuario_operativo
from app.db.session import SesionLocal
from app.models.usuarios import Usuario
from app.schemas.token import LoginEntrada, TokenRespuesta
from app.schemas.usuario import UsuarioRespuesta
from app.services.auth_service import autenticar_usuario, emitir_token

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post(
    "/login",
    response_model=TokenRespuesta,
    summary="Iniciar sesión",
    responses={401: {"description": "Credenciales inválidas."}},
)
async def iniciar_sesion(datos: LoginEntrada) -> TokenRespuesta:
    async with SesionLocal() as sesion:
        usuario = await autenticar_usuario(
            sesion, datos.correo_electronico.strip().lower(), datos.contrasena
        )
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo electrónico o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenRespuesta(
        access_token=emitir_token(usuario),
        expira_en_minutos=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.get("/yo", response_model=UsuarioRespuesta, summary="Consultar sesión actual")
async def consultar_usuario_actual(
    usuario: Annotated[Usuario, Depends(requerir_usuario_operativo)],
) -> Usuario:
    return usuario
