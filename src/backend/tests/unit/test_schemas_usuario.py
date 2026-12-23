from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.models.enums import RolUsuario
from app.schemas.usuario import AdministradorCrear, UsuarioRegistro


def fecha_mayor_de_edad():
    hoy = date.today()
    return date(hoy.year - 20, hoy.month, hoy.day)


def datos_registro(**cambios):
    datos = {
        "correo_electronico": "  Usuario@Ejemplo.COM ",
        "contrasena": "ClaveSegura123",
        "primer_nombre": " Ana ",
        "primer_apellido": " Pérez ",
        "fecha_nacimiento": fecha_mayor_de_edad(),
        "rol": RolUsuario.PACIENTE,
    }
    datos.update(cambios)
    return datos


def test_registro_normaliza_correo_y_limpia_nombres():
    usuario = UsuarioRegistro(**datos_registro())

    assert usuario.correo_electronico == "usuario@ejemplo.com"
    assert usuario.primer_nombre == "Ana"
    assert usuario.primer_apellido == "Pérez"


def test_registro_rechaza_contrasena_corta():
    with pytest.raises(ValidationError):
        UsuarioRegistro(**datos_registro(contrasena="corta"))


def test_registro_rechaza_menor_de_edad():
    with pytest.raises(
        ValidationError,
        match="18 años cumplidos",
    ):
        UsuarioRegistro(
            **datos_registro(
                fecha_nacimiento=date.today() - timedelta(days=365 * 17)
            )
        )


def test_registro_rechaza_rol_administrador():
    with pytest.raises(
        ValidationError,
        match="ADMINISTRADOR no está disponible",
    ):
        UsuarioRegistro(**datos_registro(rol=RolUsuario.ADMINISTRADOR))


@pytest.mark.parametrize(
    "rol",
    [RolUsuario.ESTUDIANTE, RolUsuario.PROFESIONAL],
)
def test_registro_exige_identificador_oficial(rol):
    with pytest.raises(
        ValidationError,
        match="identificador_oficial es obligatorio",
    ):
        UsuarioRegistro(**datos_registro(rol=rol))


def test_registro_limpia_identificador_oficial():
    usuario = UsuarioRegistro(
        **datos_registro(
            rol=RolUsuario.ESTUDIANTE,
            identificador_oficial="  ABC-123  ",
        )
    )

    assert usuario.identificador_oficial == "ABC-123"


def test_administrador_crear_normaliza_correo():
    administrador = AdministradorCrear(
        correo_electronico="  ADMIN@EJEMPLO.COM ",
        contrasena="ClaveSegura123",
        primer_nombre="Luis",
        primer_apellido="García",
        fecha_nacimiento=fecha_mayor_de_edad(),
    )

    assert administrador.correo_electronico == "admin@ejemplo.com"


def test_administrador_crear_rechaza_menor_de_edad():
    with pytest.raises(ValidationError, match="18 años cumplidos"):
        AdministradorCrear(
            correo_electronico="admin@ejemplo.com",
            contrasena="ClaveSegura123",
            primer_nombre="Luis",
            primer_apellido="García",
            fecha_nacimiento=date.today() - timedelta(days=365 * 17),
        )
