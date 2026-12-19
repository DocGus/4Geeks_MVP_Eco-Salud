import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import EstadoExpediente


class Expediente(Base):
    __tablename__ = "expedientes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    paciente_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), unique=True)
    estado: Mapped[EstadoExpediente] = mapped_column(Enum(EstadoExpediente, name="estado_expediente"), default=EstadoExpediente.vacio, server_default=text("'vacio'"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EventoExpediente(Base):
    __tablename__ = "eventos_expediente"
    __table_args__ = (Index("ix_eventos_expediente_expediente_creado_en", "expediente_id", "creado_en"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    expediente_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id"))
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    estado_origen: Mapped[EstadoExpediente] = mapped_column(Enum(EstadoExpediente, name="estado_expediente", create_type=False))
    estado_destino: Mapped[EstadoExpediente] = mapped_column(Enum(EstadoExpediente, name="estado_expediente", create_type=False))
    comentario: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
