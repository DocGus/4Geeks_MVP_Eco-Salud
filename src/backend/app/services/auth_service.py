from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import crear_token_acceso, verificar_contrasena
from app.models.usuarios import Usuario


async def autenticar_usuario(
    sesion: AsyncSession, correo_electronico: str, contrasena: str
) -> Usuario | None:
    usuario = await sesion.scalar(
        select(Usuario).where(Usuario.correo_electronico == correo_electronico)
    )
    if usuario is None or not verificar_contrasena(contrasena, usuario.contrasena_hash):
        return None
    return usuario


def emitir_token(usuario: Usuario) -> str:
    return crear_token_acceso(str(usuario.id), usuario.rol.value)
