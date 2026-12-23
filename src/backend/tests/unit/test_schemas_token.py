import pytest
from pydantic import ValidationError

from app.schemas.token import LoginEntrada, TokenRespuesta


def test_login_acepta_credenciales_validas():
    entrada = LoginEntrada(
        correo_electronico="usuario@ejemplo.com",
        contrasena="ClaveSegura123",
    )

    assert entrada.correo_electronico == "usuario@ejemplo.com"
    assert entrada.contrasena == "ClaveSegura123"


def test_login_rechaza_contrasena_corta():
    with pytest.raises(ValidationError):
        LoginEntrada(
            correo_electronico="usuario@ejemplo.com",
            contrasena="corta",
        )


def test_token_respuesta_establece_tipo_bearer():
    respuesta = TokenRespuesta(
        access_token="token-prueba",
        expira_en_minutos=120,
    )

    assert respuesta.token_type == "bearer"
    assert respuesta.access_token == "token-prueba"
    assert respuesta.expira_en_minutos == 120


def test_token_respuesta_exige_campos_obligatorios():
    with pytest.raises(ValidationError):
        TokenRespuesta(access_token="token-prueba")
