import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.dependencies import obtener_sesion
from app.main import app

BASE_PRUEBAS = "sanarte_test"
REVISION_ESPERADA = "b9f3a2c7e41d"

TABLAS_PRUEBA = (
    "actividades_economicas",
    "actividades_fisicas",
    "antecedentes_familiares",
    "antecedentes_ginecologicos",
    "antecedentes_no_patologicos",
    "antecedentes_patologicos",
    "enfermedades_familiares",
    "enfermedades_personales",
    "eventos_expediente",
    "expedientes",
    "hospitalizaciones",
    "medicamentos_actuales",
    "perfiles_estudiantes",
    "perfiles_profesionales",
    "registros_educacion",
    "registros_viajes",
    "solicitudes_reactivacion",
    "transfusiones",
    "traumatismos",
    "usuarios",
    "vinculaciones_estudiante_paciente",
    "vinculaciones_profesional_estudiante",
)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def motor_pruebas(anyio_backend):
    url = make_url(settings.DATABASE_URL).set(database=BASE_PRUEBAS)

    if url.database != BASE_PRUEBAS:
        raise RuntimeError("Destino de pruebas no autorizado.")

    if url.drivername != "postgresql+asyncpg":
        raise RuntimeError("Las pruebas requieren PostgreSQL con asyncpg.")

    motor = create_async_engine(url, pool_pre_ping=True)

    try:
        async with motor.connect() as conexion:
            base_actual = await conexion.scalar(
                text("SELECT current_database()")
            )

            if base_actual != BASE_PRUEBAS:
                raise RuntimeError(
                    "Conexión rechazada: la base no es sanarte_test."
                )

            revision = await conexion.scalar(
                text("SELECT version_num FROM alembic_version")
            )

            if revision != REVISION_ESPERADA:
                raise RuntimeError(
                    "La base de pruebas no tiene la migración esperada."
                )

        yield motor

    finally:
        await motor.dispose()


@pytest.fixture
def fabrica_sesiones_prueba(motor_pruebas):
    return async_sessionmaker(
        motor_pruebas,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest.fixture
async def cliente_integracion(motor_pruebas, fabrica_sesiones_prueba):
    async with motor_pruebas.begin() as conexion:
        await conexion.execute(
            text(
                "TRUNCATE TABLE "
                + ", ".join(f'"{tabla}"' for tabla in TABLAS_PRUEBA)
                + " RESTART IDENTITY CASCADE"
            )
        )

    async def obtener_sesion_prueba():
        async with fabrica_sesiones_prueba() as sesion:
            yield sesion

    marcador_ausente = object()
    override_anterior = app.dependency_overrides.get(
        obtener_sesion, marcador_ausente
    )
    app.dependency_overrides[obtener_sesion] = obtener_sesion_prueba

    transporte = httpx.ASGITransport(app=app)

    try:
        async with httpx.AsyncClient(
            transport=transporte,
            base_url="http://testserver",
        ) as cliente:
            yield cliente

    finally:
        if override_anterior is marcador_ausente:
            app.dependency_overrides.pop(obtener_sesion, None)
        else:
            app.dependency_overrides[obtener_sesion] = override_anterior
