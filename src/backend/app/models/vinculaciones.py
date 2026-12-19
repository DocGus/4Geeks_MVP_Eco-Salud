import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import EstadoVinculacion


class VinculacionProfesionalEstudiante(Base):
    __tablename__ = "vinculaciones_profesional_estudiante"
    __table_args__ = (
        Index("ix_vpe_profesional_estado", "profesional_id", "estado"),
        Index(
            "uq_vpe_estudiante_abierta", "estudiante_id", unique=True,
            postgresql_where=text("estado IN ('pendiente', 'activo')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    estudiante_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    profesional_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    estado: Mapped[EstadoVinculacion] = mapped_column(Enum(EstadoVinculacion, name="estado_vinculacion"), default=EstadoVinculacion.pendiente, server_default=text("'pendiente'"))
    fecha_solicitud: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fecha_respuesta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VinculacionEstudiantePaciente(Base):
    __tablename__ = "vinculaciones_estudiante_paciente"
    __table_args__ = (
        Index("ix_vep_estudiante_estado", "estudiante_id", "estado"),
        Index(
            "uq_vep_paciente_abierta", "paciente_id", unique=True,
            postgresql_where=text("estado IN ('pendiente', 'activo')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    paciente_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    estudiante_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    estado: Mapped[EstadoVinculacion] = mapped_column(Enum(EstadoVinculacion, name="estado_vinculacion", create_type=False), default=EstadoVinculacion.pendiente, server_default=text("'pendiente'"))
    fecha_solicitud: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fecha_respuesta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
