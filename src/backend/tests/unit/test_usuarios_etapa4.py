from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.models.enums import RolUsuario
from app.schemas.usuario import UsuarioRegistro
from app.services.usuario_service import ALFABETO_SANARTE, generar_identificador_sanarte


def test_identificador_sanarte_tiene_longitud_y_alfabeto_documentados():
    identificador = generar_identificador_sanarte()

    assert len(identificador) == 10
    assert set(identificador) <= set(ALFABETO_SANARTE)
    assert identificador == identificador.upper()


def test_registro_rechaza_menor_de_edad():
    with pytest.raises(ValidationError, match="18 años"):
        UsuarioRegistro(
            correo_electronico="persona@sanarte.test",
            contrasena="una-clave-segura",
            primer_nombre="Persona",
            primer_apellido="Menor",
            fecha_nacimiento=date.today() - timedelta(days=18 * 365 - 1),
            rol=RolUsuario.PACIENTE,
        )


def test_registro_publico_rechaza_administrador():
    with pytest.raises(ValidationError, match="ADMINISTRADOR"):
        UsuarioRegistro(
            correo_electronico="admin@sanarte.test",
            contrasena="una-clave-segura",
            primer_nombre="Admin",
            primer_apellido="No permitido",
            fecha_nacimiento=date(1990, 1, 1),
            rol=RolUsuario.ADMINISTRADOR,
        )


def test_registro_profesional_exige_identificador_oficial():
    with pytest.raises(ValidationError, match="identificador_oficial"):
        UsuarioRegistro(
            correo_electronico="profesional@sanarte.test",
            contrasena="una-clave-segura",
            primer_nombre="Profesional",
            primer_apellido="Sin credencial",
            fecha_nacimiento=date(1990, 1, 1),
            rol=RolUsuario.PROFESIONAL,
        )
