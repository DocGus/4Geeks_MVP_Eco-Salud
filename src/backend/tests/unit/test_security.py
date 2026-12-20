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
    token = security.crear_token_acceso(str(uuid4()), "ESTUDIANTE")
    manipulado = f"{token[:-1]}{'a' if token[-1] != 'a' else 'b'}"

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
