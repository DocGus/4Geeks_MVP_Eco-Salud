
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import EstadoExpediente


class ExpedienteAdministrativoRespuesta(BaseModel):
    """Información mínima visible para el administrador."""

    id: UUID
    paciente_identificador_sanarte: str
    estado: EstadoExpediente


class ExpedienteListadoRespuesta(BaseModel):
    """Resumen de expediente visible para usuarios autorizados."""

    id: UUID
    paciente_identificador_sanarte: str
    estado: EstadoExpediente
    creado_en: datetime
    actualizado_en: datetime


class ExpedienteDetalleRespuesta(ExpedienteListadoRespuesta):
    """Detalle clínico disponible para usuarios con acceso autorizado."""

    antecedente_no_patologico: dict[str, Any] | None = None
    antecedente_patologico: dict[str, Any] | None = None
    antecedente_familiar: dict[str, Any] | None = None
    antecedente_ginecologico: dict[str, Any] | None = None


class ResolverRevisionEntrada(BaseModel):
    """Decisión del profesional sobre un expediente en revisión."""

    aprobar: bool
    comentario: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validar_comentario(self):
        if not self.aprobar and not (
            self.comentario and self.comentario.strip()
        ):
            raise ValueError(
                "El comentario es obligatorio al solicitar correcciones."
            )
        return self


class SolicitarCorreccionEntrada(BaseModel):
    """Motivo de corrección solicitado por el paciente."""

    motivo: str = Field(min_length=1, max_length=2000)

    @field_validator("motivo")
    @classmethod
    def validar_motivo(cls, valor: str) -> str:
        valor = valor.strip()
        if not valor:
            raise ValueError("El motivo de corrección es obligatorio.")
        return valor


class ExpedienteTransicionRespuesta(BaseModel):
    """Resultado de una transición de estado."""

    id: UUID
    estado: EstadoExpediente
    actualizado_en: datetime


class EventoExpedienteRespuesta(BaseModel):
    """Evento registrado en el historial del expediente."""

    id: UUID
    actor_id: UUID
    estado_origen: EstadoExpediente
    estado_destino: EstadoExpediente
    comentario: str | None
    creado_en: datetime
