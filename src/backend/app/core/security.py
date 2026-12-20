from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from passlib.context import CryptContext

from app.core.config import settings

contexto_contrasenas = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_contrasena(contrasena: str) -> str:
    return contexto_contrasenas.hash(contrasena)


def verificar_contrasena(contrasena_plana: str, contrasena_hash: str) -> bool:
    return contexto_contrasenas.verify(contrasena_plana, contrasena_hash)


def crear_token_acceso(usuario_id: str, rol: str) -> str:
    ahora = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": usuario_id,
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "tipo": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decodificar_token_acceso(token: str) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
        options={"require": ["sub", "rol", "iat", "exp", "tipo"]},
    )
    if payload.get("tipo") != "access":
        raise jwt.InvalidTokenError("Tipo de token no válido")
    return payload
