import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import EstadoSolicitud, RolUsuario, TipoInactivacion


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    identificador_sanarte: Mapped[str] = mapped_column(Text, unique=True)
    correo_electronico: Mapped[str] = mapped_column(Text, unique=True)
    contrasena_hash: Mapped[str] = mapped_column(Text)
    primer_nombre: Mapped[str] = mapped_column(Text)
    primer_apellido: Mapped[str] = mapped_column(Text)
    fecha_nacimiento: Mapped[date] = mapped_column(Date)
    rol: Mapped[RolUsuario] = mapped_column(Enum(RolUsuario, name="rol_usuario"))
    esta_activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    tipo_inactivacion: Mapped[TipoInactivacion | None] = mapped_column(Enum(TipoInactivacion, name="tipo_inactivacion"), nullable=True)
    fecha_inactivacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PerfilProfesional(Base):
    __tablename__ = "perfiles_profesionales"

    usuario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), primary_key=True)
    identificador_oficial: Mapped[str] = mapped_column(Text)
    esta_validado: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    validado_por: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    fecha_validacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PerfilEstudiante(Base):
    __tablename__ = "perfiles_estudiantes"

    usuario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), primary_key=True)
    identificador_oficial: Mapped[str] = mapped_column(Text)


class SolicitudReactivacion(Base):
    __tablename__ = "solicitudes_reactivacion"
    __table_args__ = (
        Index("ix_solicitudes_reactivacion_estado_creado_en", "estado", "creado_en"),
        Index("ix_solicitudes_reactivacion_usuario_id", "usuario_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    usuario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"))
    mensaje: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado: Mapped[EstadoSolicitud] = mapped_column(Enum(EstadoSolicitud, name="estado_solicitud"), default=EstadoSolicitud.pendiente, server_default=text("'pendiente'"))
    resuelto_por: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    fecha_resolucion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
