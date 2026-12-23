from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.core import security


def test_hash_y_verificacion_de_contrasena():
    hash_contrasena = security.hash_contrasena("una-contrasena-segura")

    assert hash_contrasena.startswith("$2b$")
    assert security.verificar_contrasena("una-contrasena-segura", hash_contrasena)
    assert not security.verificar_contrasena("otra-contrasena", hash_contrasena)


def test_token_acceso_contiene_claims_y_se_decodifica():
    usuario_id = str(uuid4())
    token = security.crear_token_acceso(usuario_id, "PACIENTE")
    payload = security.decodificar_token_acceso(token)

    assert payload["sub"] == usuario_id
    assert payload["rol"] == "PACIENTE"
    assert payload["tipo"] == "access"
    assert payload["exp"] - payload["iat"] == 120 * 60


def test_token_manipulado_es_rechazado():
    import base64

    token = security.crear_token_acceso(str(uuid4()), "ESTUDIANTE")
    partes = token.split(".")
    firma = partes[2]

    firma_bytes = base64.urlsafe_b64decode(
        firma + "=" * (-len(firma) % 4)
    )
    firma_alterada = bytes([firma_bytes[0] ^ 1]) + firma_bytes[1:]
    partes[2] = base64.urlsafe_b64encode(firma_alterada).decode().rstrip("=")
    manipulado = ".".join(partes)

    with pytest.raises(jwt.InvalidTokenError):
        security.decodificar_token_acceso(manipulado)


def test_token_vencido_es_rechazado(monkeypatch):
    ahora = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "rol": "PACIENTE",
            "iat": ahora - timedelta(minutes=121),
            "exp": ahora - timedelta(minutes=1),
            "tipo": "access",
        },
        security.settings.SECRET_KEY,
        algorithm=security.settings.ALGORITHM,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        security.decodificar_token_acceso(token)


def test_token_de_tipo_incorrecto_es_rechazado():
    ahora = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "rol": "PACIENTE",
            "iat": ahora,
            "exp": ahora + timedelta(minutes=5),
            "tipo": "refresh",
        },
        security.settings.SECRET_KEY,
        algorithm=security.settings.ALGORITHM,
    )

    with pytest.raises(
        jwt.InvalidTokenError,
        match="Tipo de token no válido",
    ):
        security.decodificar_token_acceso(token)
