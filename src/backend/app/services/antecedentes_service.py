from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Boolean, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.antecedentes import (
    ActividadEconomica,
    ActividadFisica,
    AntecedenteFamiliar,
    AntecedenteGinecologico,
    AntecedenteNoPatologico,
    AntecedentePatologico,
    EnfermedadFamiliar,
    EnfermedadPersonal,
    Hospitalizacion,
    MedicamentoActual,
    RegistroEducacion,
    RegistroViaje,
    Transfusion,
    Traumatismo,
)
from app.models.enums import EstadoExpediente, RolUsuario
from app.models.expedientes import Expediente
from app.models.usuarios import Usuario
from app.services.expediente_service import (
    ErrorExpediente,
    _tiene_acceso,
)

_CONFIGURACION = {
    "no_patologico": (
        AntecedenteNoPatologico,
        {
            "registros_educacion": RegistroEducacion,
            "actividades_economicas": ActividadEconomica,
            "registros_viajes": RegistroViaje,
            "actividades_fisicas": ActividadFisica,
        },
    ),
    "patologico": (
        AntecedentePatologico,
        {
            "enfermedades_personales": EnfermedadPersonal,
            "medicamentos_actuales": MedicamentoActual,
            "hospitalizaciones": Hospitalizacion,
            "traumatismos": Traumatismo,
            "transfusiones": Transfusion,
        },
    ),
    "familiar": (
        AntecedenteFamiliar,
        {
            "enfermedades_familiares": EnfermedadFamiliar,
        },
    ),
    "ginecologico": (
        AntecedenteGinecologico,
        {},
    ),
}


def _serializar(modelo: object, relaciones: tuple[str, ...]) -> dict:
    """Serializa un modelo y sus relaciones sin ciclos."""
    datos = {
        columna.key: getattr(modelo, columna.key)
        for columna in modelo.__mapper__.column_attrs
    }

    for relacion in relaciones:
        datos[relacion] = [
            {
                columna.key: getattr(registro, columna.key)
                for columna in registro.__mapper__.column_attrs
            }
            for registro in getattr(modelo, relacion)
        ]

    return datos


async def _obtener_expediente_autorizado(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
    *,
    bloquear: bool = False,
) -> Expediente:
    """Comprueba existencia, actividad y vinculación del usuario."""
    consulta = select(Expediente).where(
        Expediente.id == expediente_id
    )

    if bloquear:
        consulta = consulta.with_for_update()

    expediente = await sesion.scalar(consulta)

    if expediente is None:
        raise ErrorExpediente("No se encontró el expediente.", 404)

    if not usuario.esta_activo:
        raise ErrorExpediente("El usuario no está activo.", 403)

    if usuario.rol is RolUsuario.ADMINISTRADOR:
        raise ErrorExpediente(
            "El administrador no tiene acceso al contenido clínico.",
            403,
        )

    if not await _tiene_acceso(sesion, usuario, expediente):
        raise ErrorExpediente("No tienes acceso a este expediente.", 404)

    return expediente


def _validar_lectura(
    expediente: Expediente,
    usuario: Usuario,
) -> None:
    """Aplica la visibilidad clínica según rol y estado."""
    estado = expediente.estado

    if usuario.rol is RolUsuario.ESTUDIANTE:
        permitidos = {
            EstadoExpediente.en_progreso,
            EstadoExpediente.en_revision,
            EstadoExpediente.aprobado,
            EstadoExpediente.confirmado,
        }
    elif usuario.rol is RolUsuario.PROFESIONAL:
        permitidos = {
            EstadoExpediente.en_revision,
            EstadoExpediente.aprobado,
            EstadoExpediente.confirmado,
        }
    elif usuario.rol is RolUsuario.PACIENTE:
        permitidos = {
            EstadoExpediente.aprobado,
            EstadoExpediente.confirmado,
        }
    else:
        permitidos = set()

    if estado not in permitidos:
        raise ErrorExpediente(
            "No tienes permiso para consultar los antecedentes "
            "en el estado actual del expediente.",
            403,
        )


def _validar_edicion(
    expediente: Expediente,
    usuario: Usuario,
) -> None:
    """Solo el estudiante puede editar durante la captura."""
    if usuario.rol is not RolUsuario.ESTUDIANTE:
        raise ErrorExpediente(
            "Solo el estudiante asignado puede editar antecedentes.",
            403,
        )

    if expediente.estado is not EstadoExpediente.en_progreso:
        raise ErrorExpediente(
            "Los antecedentes solo pueden editarse durante la captura.",
            409,
        )


async def _obtener_categoria(
    sesion: AsyncSession,
    expediente_id: UUID,
    modelo: type,
    relaciones: dict,
) -> object | None:
    consulta = select(modelo).where(
        modelo.expediente_id == expediente_id
    )

    for nombre in relaciones:
        consulta = consulta.options(
            selectinload(getattr(modelo, nombre))
        )

    return await sesion.scalar(consulta)


async def obtener_categoria(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
    categoria: str,
) -> dict | None:
    """Consulta una categoría con las restricciones de visibilidad."""
    if categoria not in _CONFIGURACION:
        raise ErrorExpediente("Categoría de antecedentes no válida.", 404)

    expediente = await _obtener_expediente_autorizado(
        sesion,
        expediente_id,
        usuario,
    )

    _validar_lectura(expediente, usuario)

    modelo, relaciones = _CONFIGURACION[categoria]

    antecedente = await _obtener_categoria(
        sesion,
        expediente_id,
        modelo,
        relaciones,
    )

    if antecedente is None:
        return None

    return _serializar(antecedente, tuple(relaciones))


def _limpiar_categoria(
    antecedente: object,
    relaciones: dict,
) -> None:
    """Elimina los datos clínicos al marcar no_aplica."""
    campos_excluidos = {
        "id",
        "expediente_id",
        "no_aplica",
        "creado_en",
        "actualizado_en",
    }

    for columna in antecedente.__mapper__.column_attrs:
        nombre = columna.key

        if nombre in campos_excluidos:
            continue

        tipo_columna = columna.columns[0].type
        valor = (
            False
            if isinstance(tipo_columna, Boolean)
            else None
        )
        setattr(antecedente, nombre, valor)

    for nombre in relaciones:
        setattr(antecedente, nombre, [])


async def guardar_categoria(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
    categoria: str,
    datos: BaseModel,
) -> dict:
    """Crea o reemplaza una categoría dentro de una transacción."""
    if categoria not in _CONFIGURACION:
        raise ErrorExpediente("Categoría de antecedentes no válida.", 404)

    expediente = await _obtener_expediente_autorizado(
        sesion,
        expediente_id,
        usuario,
        bloquear=True,
    )

    _validar_edicion(expediente, usuario)

    modelo, relaciones = _CONFIGURACION[categoria]

    antecedente = await _obtener_categoria(
        sesion,
        expediente_id,
        modelo,
        relaciones,
    )

    if antecedente is None:
        antecedente = modelo(
            expediente_id=expediente_id,
            no_aplica=False,
        )
        sesion.add(antecedente)

    contenido = datos.model_dump()
    no_aplica = contenido.pop("no_aplica", False)

    try:
        antecedente.no_aplica = no_aplica

        if no_aplica:
            _limpiar_categoria(antecedente, relaciones)
        else:
            for nombre, valor in contenido.items():
                if nombre not in relaciones:
                    setattr(antecedente, nombre, valor)

            for nombre, modelo_hijo in relaciones.items():
                registros = contenido.get(nombre, [])
                setattr(
                    antecedente,
                    nombre,
                    [
                        modelo_hijo(**registro)
                        for registro in registros
                    ],
                )

        antecedente.actualizado_en = datetime.now(UTC)

        await sesion.flush()
        await sesion.commit()

    except Exception:
        await sesion.rollback()
        raise

    return _serializar(antecedente, tuple(relaciones))
