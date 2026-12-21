
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.models.antecedentes import (
    AntecedenteFamiliar,
    AntecedenteGinecologico,
    AntecedenteNoPatologico,
    AntecedentePatologico,
)
from app.models.enums import EstadoExpediente, EstadoVinculacion, RolUsuario
from app.models.expedientes import EventoExpediente, Expediente
from app.models.usuarios import PerfilProfesional, Usuario
from app.models.vinculaciones import (
    VinculacionEstudiantePaciente,
    VinculacionProfesionalEstudiante,
)


class ErrorExpediente(Exception):
    def __init__(self, mensaje: str, estado: int = 400):
        self.mensaje = mensaje
        self.estado = estado
        super().__init__(mensaje)


_RELACIONES_ANTECEDENTES = {
    AntecedenteNoPatologico: (
        "registros_educacion",
        "actividades_economicas",
        "registros_viajes",
        "actividades_fisicas",
    ),
    AntecedentePatologico: (
        "enfermedades_personales",
        "medicamentos_actuales",
        "hospitalizaciones",
        "traumatismos",
        "transfusiones",
    ),
    AntecedenteFamiliar: ("enfermedades_familiares",),
    AntecedenteGinecologico: (),
}

_MODELOS_ANTECEDENTES = (
    AntecedenteNoPatologico,
    AntecedentePatologico,
    AntecedenteFamiliar,
    AntecedenteGinecologico,
)


def _serializar_modelo(
    modelo: object,
    relaciones: tuple[str, ...] = (),
) -> dict:
    """Convierte un modelo ORM en un diccionario sin relaciones circulares."""
    datos = {
        columna.key: getattr(modelo, columna.key)
        for columna in modelo.__mapper__.column_attrs
    }

    for nombre in relaciones:
        datos[nombre] = [
            _serializar_modelo(registro)
            for registro in getattr(modelo, nombre)
        ]

    return datos


def _tiene_informacion(antecedente: object) -> bool:
    """Comprueba si una categoría contiene información capturada."""
    if antecedente.no_aplica:
        return True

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

        valor = getattr(antecedente, nombre)

        if isinstance(valor, bool):
            if valor:
                return True
        elif isinstance(valor, str):
            if valor.strip():
                return True
        elif isinstance(valor, (list, tuple)):
            if valor:
                return True
        elif valor is not None:
            return True

    for relacion in _RELACIONES_ANTECEDENTES[type(antecedente)]:
        if getattr(antecedente, relacion):
            return True

    return False


async def _obtener_antecedente(
    sesion: AsyncSession,
    expediente_id: UUID,
    modelo: type,
) -> object | None:
    """Obtiene una categoría con todas sus relaciones cargadas."""
    consulta = select(modelo).where(
        modelo.expediente_id == expediente_id
    )

    for relacion in _RELACIONES_ANTECEDENTES[modelo]:
        consulta = consulta.options(
            selectinload(getattr(modelo, relacion))
        )

    return await sesion.scalar(consulta)


async def _validar_categorias(
    sesion: AsyncSession,
    expediente_id: UUID,
) -> None:
    """Exige información o no_aplica en las cuatro categorías."""
    for modelo in _MODELOS_ANTECEDENTES:
        antecedente = await _obtener_antecedente(
            sesion,
            expediente_id,
            modelo,
        )

        if antecedente is None or not _tiene_informacion(antecedente):
            raise ErrorExpediente(
                "Debes completar o marcar como no aplicables "
                "las cuatro categorías antes de enviar a revisión.",
                409,
            )


async def _tiene_acceso(
    sesion: AsyncSession,
    usuario: Usuario,
    expediente: Expediente,
) -> bool:
    """Comprueba el acceso según rol y vinculaciones vigentes."""
    if not usuario.esta_activo:
        return False

    if usuario.rol is RolUsuario.ADMINISTRADOR:
        return True

    if usuario.rol is RolUsuario.PACIENTE:
        return usuario.id == expediente.paciente_id

    if usuario.rol is RolUsuario.ESTUDIANTE:
        paciente = aliased(Usuario)

        vinculacion = await sesion.scalar(
            select(VinculacionEstudiantePaciente.id)
            .join(
                paciente,
                paciente.id == VinculacionEstudiantePaciente.paciente_id,
            )
            .where(
                VinculacionEstudiantePaciente.paciente_id
                == expediente.paciente_id,
                VinculacionEstudiantePaciente.estudiante_id == usuario.id,
                VinculacionEstudiantePaciente.estado
                == EstadoVinculacion.activo,
                paciente.rol == RolUsuario.PACIENTE,
                paciente.esta_activo.is_(True),
            )
        )

        return vinculacion is not None

    if usuario.rol is RolUsuario.PROFESIONAL:
        perfil = await sesion.scalar(
            select(PerfilProfesional).where(
                PerfilProfesional.usuario_id == usuario.id,
                PerfilProfesional.esta_validado.is_(True),
            )
        )

        if perfil is None:
            return False

        estudiante = aliased(Usuario)
        paciente = aliased(Usuario)

        vinculacion = await sesion.scalar(
            select(VinculacionEstudiantePaciente.id)
            .join(
                VinculacionProfesionalEstudiante,
                VinculacionProfesionalEstudiante.estudiante_id
                == VinculacionEstudiantePaciente.estudiante_id,
            )
            .join(
                estudiante,
                estudiante.id
                == VinculacionEstudiantePaciente.estudiante_id,
            )
            .join(
                paciente,
                paciente.id == VinculacionEstudiantePaciente.paciente_id,
            )
            .where(
                VinculacionEstudiantePaciente.paciente_id
                == expediente.paciente_id,
                VinculacionEstudiantePaciente.estado
                == EstadoVinculacion.activo,
                VinculacionProfesionalEstudiante.profesional_id
                == usuario.id,
                VinculacionProfesionalEstudiante.estado
                == EstadoVinculacion.activo,
                estudiante.rol == RolUsuario.ESTUDIANTE,
                estudiante.esta_activo.is_(True),
                paciente.rol == RolUsuario.PACIENTE,
                paciente.esta_activo.is_(True),
            )
        )

        return vinculacion is not None

    return False


async def listar_expedientes(
    sesion: AsyncSession,
    usuario: Usuario,
    estado: EstadoExpediente | None = None,
) -> list[dict]:
    """Lista expedientes accesibles sin exponer contenido clínico al admin."""
    if not usuario.esta_activo:
        raise ErrorExpediente("El usuario no está activo.", 403)

    consulta = (
        select(Expediente, Usuario.identificador_sanarte)
        .join(Usuario, Usuario.id == Expediente.paciente_id)
        .order_by(Expediente.creado_en.desc())
    )

    if estado is not None:
        consulta = consulta.where(Expediente.estado == estado)

    resultados = (await sesion.execute(consulta)).all()
    respuesta = []

    for expediente, identificador in resultados:
        if not await _tiene_acceso(sesion, usuario, expediente):
            continue

        if usuario.rol is RolUsuario.ADMINISTRADOR:
            respuesta.append(
                {
                    "id": expediente.id,
                    "paciente_identificador_sanarte": identificador,
                    "estado": expediente.estado,
                }
            )
        else:
            respuesta.append(
                {
                    "id": expediente.id,
                    "paciente_identificador_sanarte": identificador,
                    "estado": expediente.estado,
                    "creado_en": expediente.creado_en,
                    "actualizado_en": expediente.actualizado_en,
                }
            )

    return respuesta


async def obtener_expediente(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
) -> dict:
    """Obtiene el detalle clínico o administrativo según el rol."""
    expediente = await sesion.get(Expediente, expediente_id)

    if expediente is None:
        raise ErrorExpediente("No se encontró el expediente.", 404)

    if not await _tiene_acceso(sesion, usuario, expediente):
        raise ErrorExpediente("No tienes acceso a este expediente.", 404)

    paciente = await sesion.get(Usuario, expediente.paciente_id)

    if paciente is None:
        raise ErrorExpediente("No se encontró el paciente.", 404)

    detalle = {
        "id": expediente.id,
        "paciente_identificador_sanarte": paciente.identificador_sanarte,
        "estado": expediente.estado,
    }

    if usuario.rol is RolUsuario.ADMINISTRADOR:
        return detalle

    detalle.update(
        {
            "creado_en": expediente.creado_en,
            "actualizado_en": expediente.actualizado_en,
        }
    )

    nombres = {
        AntecedenteNoPatologico: "antecedente_no_patologico",
        AntecedentePatologico: "antecedente_patologico",
        AntecedenteFamiliar: "antecedente_familiar",
        AntecedenteGinecologico: "antecedente_ginecologico",
    }

    for modelo, nombre in nombres.items():
        antecedente = await _obtener_antecedente(
            sesion,
            expediente.id,
            modelo,
        )

        detalle[nombre] = (
            _serializar_modelo(
                antecedente,
                _RELACIONES_ANTECEDENTES[modelo],
            )
            if antecedente is not None
            else None
        )

    return detalle


async def _transicionar(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
    estado_origen: EstadoExpediente,
    estado_destino: EstadoExpediente,
    rol_requerido: RolUsuario,
    comentario: str | None = None,
    requiere_categorias: bool = False,
) -> dict:
    """Ejecuta y registra una transición dentro de una transacción."""
    if usuario.rol is not rol_requerido:
        raise ErrorExpediente(
            "No tienes permiso para realizar esta acción.",
            403,
        )

    if not usuario.esta_activo:
        raise ErrorExpediente("El usuario no está activo.", 403)

    expediente = await sesion.scalar(
        select(Expediente)
        .where(Expediente.id == expediente_id)
        .with_for_update()
    )

    if expediente is None:
        raise ErrorExpediente("No se encontró el expediente.", 404)

    if not await _tiene_acceso(sesion, usuario, expediente):
        raise ErrorExpediente("No tienes acceso a este expediente.", 404)

    if expediente.estado != estado_origen:
        raise ErrorExpediente(
            "La transición no está permitida desde el estado actual.",
            409,
        )

    if requiere_categorias:
        await _validar_categorias(sesion, expediente_id)

    ahora = datetime.now(UTC)
    expediente.estado = estado_destino
    expediente.actualizado_en = ahora

    evento = EventoExpediente(
        expediente_id=expediente.id,
        actor_id=usuario.id,
        estado_origen=estado_origen,
        estado_destino=estado_destino,
        comentario=comentario,
    )

    sesion.add(evento)

    await sesion.commit()
    await sesion.refresh(expediente)
    await sesion.refresh(evento)

    return {
        "id": expediente.id,
        "estado": expediente.estado,
        "actualizado_en": expediente.actualizado_en,
    }


async def iniciar_expediente(
    sesion: AsyncSession,
    expediente_id: UUID,
    estudiante: Usuario,
) -> dict:
    """Inicia explícitamente la captura de antecedentes."""
    return await _transicionar(
        sesion,
        expediente_id,
        estudiante,
        EstadoExpediente.vacio,
        EstadoExpediente.en_progreso,
        RolUsuario.ESTUDIANTE,
    )


async def enviar_a_revision(
    sesion: AsyncSession,
    expediente_id: UUID,
    estudiante: Usuario,
) -> dict:
    """Valida las cuatro categorías y envía el expediente a revisión."""
    return await _transicionar(
        sesion,
        expediente_id,
        estudiante,
        EstadoExpediente.en_progreso,
        EstadoExpediente.en_revision,
        RolUsuario.ESTUDIANTE,
        requiere_categorias=True,
    )


async def resolver_revision(
    sesion: AsyncSession,
    expediente_id: UUID,
    profesional: Usuario,
    aprobar: bool,
    comentario: str | None = None,
) -> dict:
    """Aprueba el expediente o lo devuelve para correcciones."""
    if not aprobar and not (comentario and comentario.strip()):
        raise ErrorExpediente(
            "El comentario es obligatorio al solicitar correcciones."
        )

    return await _transicionar(
        sesion,
        expediente_id,
        profesional,
        EstadoExpediente.en_revision,
        (
            EstadoExpediente.aprobado
            if aprobar
            else EstadoExpediente.en_progreso
        ),
        RolUsuario.PROFESIONAL,
        comentario.strip() if comentario else None,
    )


async def confirmar_expediente(
    sesion: AsyncSession,
    expediente_id: UUID,
    paciente: Usuario,
) -> dict:
    """Permite al paciente confirmar el expediente aprobado."""
    return await _transicionar(
        sesion,
        expediente_id,
        paciente,
        EstadoExpediente.aprobado,
        EstadoExpediente.confirmado,
        RolUsuario.PACIENTE,
    )


async def solicitar_correccion_paciente(
    sesion: AsyncSession,
    expediente_id: UUID,
    paciente: Usuario,
    motivo: str,
) -> dict:
    """Devuelve el expediente aprobado a captura con motivo obligatorio."""
    if not motivo or not motivo.strip():
        raise ErrorExpediente(
            "Debes indicar el motivo de la corrección."
        )

    return await _transicionar(
        sesion,
        expediente_id,
        paciente,
        EstadoExpediente.aprobado,
        EstadoExpediente.en_progreso,
        RolUsuario.PACIENTE,
        motivo.strip(),
    )


async def obtener_historial(
    sesion: AsyncSession,
    expediente_id: UUID,
    usuario: Usuario,
) -> list[dict]:
    """Consulta el historial para usuarios con acceso clínico autorizado."""
    expediente = await sesion.get(Expediente, expediente_id)

    if expediente is None:
        raise ErrorExpediente("No se encontró el expediente.", 404)

    if usuario.rol is RolUsuario.ADMINISTRADOR:
        raise ErrorExpediente(
            "El administrador no tiene acceso al historial clínico.",
            403,
        )

    if not await _tiene_acceso(sesion, usuario, expediente):
        raise ErrorExpediente("No tienes acceso a este expediente.", 404)

    consulta = (
        select(EventoExpediente)
        .where(EventoExpediente.expediente_id == expediente_id)
        .order_by(EventoExpediente.creado_en.asc())
    )

    eventos = (await sesion.scalars(consulta)).all()

    return [
        {
            "id": evento.id,
            "actor_id": evento.actor_id,
            "estado_origen": evento.estado_origen,
            "estado_destino": evento.estado_destino,
            "comentario": evento.comentario,
            "creado_en": evento.creado_en,
        }
        for evento in eventos
    ]
