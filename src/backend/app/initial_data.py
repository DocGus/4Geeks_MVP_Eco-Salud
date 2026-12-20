"""Crea de forma interactiva el primer administrador de SanArte."""

import asyncio
from datetime import date
from getpass import getpass

from app.db.session import SesionLocal
from app.schemas.usuario import AdministradorCrear
from app.services.usuario_service import (
    crear_primer_administrador,
    obtener_administrador_inicial,
)


def _solicitar_datos() -> AdministradorCrear:
    return AdministradorCrear(
        correo_electronico=input("Correo electrónico del administrador: "),
        contrasena=getpass("Contraseña (no se mostrará): "),
        primer_nombre=input("Primer nombre: ").strip(),
        primer_apellido=input("Primer apellido: ").strip(),
        fecha_nacimiento=date.fromisoformat(
            input("Fecha de nacimiento (AAAA-MM-DD): ")
        ),
    )


async def ejecutar() -> None:
    async with SesionLocal() as sesion:
        if await obtener_administrador_inicial(sesion):
            await sesion.rollback()
            print("El administrador inicial ya existe; no se creó otra cuenta.")
            return
        # El advisory lock es transaccional. Se libera antes de pedir datos por consola.
        await sesion.rollback()

    datos = _solicitar_datos()

    async with SesionLocal() as sesion:
        _, creado = await crear_primer_administrador(sesion, datos)
        if not creado:
            print("El administrador inicial ya existe; no se creó otra cuenta.")
            return
        print("Administrador inicial creado correctamente.")


if __name__ == "__main__":
    asyncio.run(ejecutar())
