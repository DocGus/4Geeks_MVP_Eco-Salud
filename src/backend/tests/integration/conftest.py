import pytest


@pytest.fixture
def registrar_usuario(cliente_integracion):
    async def _registrar(
        rol,
        correo,
        identificador_oficial=None,
    ):
        contrasena = "SanArte_Test_2026"

        datos = {
            "correo_electronico": correo,
            "contrasena": contrasena,
            "primer_nombre": "Usuario",
            "primer_apellido": "Prueba",
            "fecha_nacimiento": "1990-01-15",
            "rol": rol,
        }

        if identificador_oficial is not None:
            datos["identificador_oficial"] = identificador_oficial

        respuesta = await cliente_integracion.post(
            "/api/v1/usuarios/registro",
            json=datos,
        )
        assert respuesta.status_code == 201, respuesta.text

        login = await cliente_integracion.post(
            "/api/v1/auth/login",
            json={
                "correo_electronico": correo,
                "contrasena": contrasena,
            },
        )
        assert login.status_code == 200, login.text

        token = login.json()["access_token"]

        return {
            "usuario": respuesta.json(),
            "token": token,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    return _registrar


@pytest.fixture
def crear_administrador(cliente_integracion, fabrica_sesiones_prueba):
    from datetime import date

    from app.core.security import hash_contrasena
    from app.models.enums import RolUsuario
    from app.models.usuarios import Usuario

    async def _crear():
        contrasena = "SanArte_Admin_2026"
        correo = "admin.integracion@sanarte.test"

        async with fabrica_sesiones_prueba() as sesion:
            administrador = Usuario(
                identificador_sanarte="ADMIN00001",
                correo_electronico=correo,
                contrasena_hash=hash_contrasena(contrasena),
                primer_nombre="Admin",
                primer_apellido="Integracion",
                fecha_nacimiento=date(1985, 1, 15),
                rol=RolUsuario.ADMINISTRADOR,
            )
            sesion.add(administrador)
            await sesion.commit()

        login = await cliente_integracion.post(
            "/api/v1/auth/login",
            json={
                "correo_electronico": correo,
                "contrasena": contrasena,
            },
        )
        assert login.status_code == 200, login.text

        token = login.json()["access_token"]

        return {
            "usuario": administrador,
            "token": token,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    return _crear
