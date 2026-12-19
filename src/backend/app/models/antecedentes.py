import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _columna_id() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))


def _columna_expediente() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id"), unique=True)


def _columna_no_aplica() -> Mapped[bool]:
    return mapped_column(Boolean, default=False, server_default=text("false"))


class AntecedenteNoPatologico(Base):
    __tablename__ = "antecedentes_no_patologicos"

    id: Mapped[uuid.UUID] = _columna_id()
    expediente_id: Mapped[uuid.UUID] = _columna_expediente()
    no_aplica: Mapped[bool] = _columna_no_aplica()

    sexo: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo_sangre: Mapped[str | None] = mapped_column(Text, nullable=True)
    grupo_etnico: Mapped[str | None] = mapped_column(Text, nullable=True)

    nacimiento_pais: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_estado: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_ciudad: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_barrio: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_calle: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_numero_exterior_interior: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_codigo_postal: Mapped[str | None] = mapped_column(Text, nullable=True)
    nacimiento_otra_informacion: Mapped[str | None] = mapped_column(Text, nullable=True)

    residencia_pais: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_estado: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_ciudad: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_barrio: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_calle: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_numero_exterior_interior: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_codigo_postal: Mapped[str | None] = mapped_column(Text, nullable=True)
    residencia_otra_informacion: Mapped[str | None] = mapped_column(Text, nullable=True)

    nacionalidad: Mapped[str | None] = mapped_column(Text, nullable=True)
    idiomas: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    estado_civil: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo_vivienda: Mapped[str | None] = mapped_column(Text, nullable=True)
    cohabitantes: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    dependientes: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    pasatiempos: Mapped[str | None] = mapped_column(Text, nullable=True)
    religiones: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    club_deportivo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    eventos_culturales: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    reuniones_sociales: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    voluntariado: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    actividades_sociales_notas: Mapped[str | None] = mapped_column(Text, nullable=True)
    viajes_recientes_notas: Mapped[str | None] = mapped_column(Text, nullable=True)

    realiza_ejercicio: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    ejercicio_notas: Mapped[str | None] = mapped_column(Text, nullable=True)

    higiene: Mapped[str | None] = mapped_column(Text, nullable=True)
    tiene_tatuajes: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    zonas_tatuajes: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    tiene_perforaciones: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    zonas_perforaciones: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    consume_tabaco: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    frecuencia_tabaco: Mapped[str | None] = mapped_column(Text, nullable=True)
    dias_tabaco_semana: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    cantidad_tabaco: Mapped[str | None] = mapped_column(Text, nullable=True)
    consume_alcohol: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    tipo_alcohol: Mapped[str | None] = mapped_column(Text, nullable=True)
    frecuencia_alcohol: Mapped[str | None] = mapped_column(Text, nullable=True)
    dias_alcohol_semana: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    cantidad_alcohol: Mapped[str | None] = mapped_column(Text, nullable=True)
    consume_drogas: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    tipo_droga: Mapped[str | None] = mapped_column(Text, nullable=True)
    frecuencia_drogas: Mapped[str | None] = mapped_column(Text, nullable=True)
    dias_drogas_semana: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    cantidad_drogas: Mapped[str | None] = mapped_column(Text, nullable=True)
    adicciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    otros_habitos: Mapped[str | None] = mapped_column(Text, nullable=True)

    comidas_al_dia: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    suplementos_dieta: Mapped[str | None] = mapped_column(Text, nullable=True)
    alimentos_preferidos: Mapped[str | None] = mapped_column(Text, nullable=True)
    alimentos_evitados: Mapped[str | None] = mapped_column(Text, nullable=True)

    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    registros_educacion: Mapped[list["RegistroEducacion"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    actividades_economicas: Mapped[list["ActividadEconomica"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    registros_viajes: Mapped[list["RegistroViaje"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    actividades_fisicas: Mapped[list["ActividadFisica"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class RegistroEducacion(Base):
    __tablename__ = "registros_educacion"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_no_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_no_patologicos.id", ondelete="CASCADE"))
    nivel: Mapped[str] = mapped_column(Text)
    institucion: Mapped[str | None] = mapped_column(Text, nullable=True)
    titulo_obtenido: Mapped[str | None] = mapped_column(Text, nullable=True)
    ano: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)


class ActividadEconomica(Base):
    __tablename__ = "actividades_economicas"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_no_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_no_patologicos.id", ondelete="CASCADE"))
    tipo_empleo: Mapped[str] = mapped_column(Text)
    sector: Mapped[str | None] = mapped_column(Text, nullable=True)
    sector_otro: Mapped[str | None] = mapped_column(Text, nullable=True)
    puesto: Mapped[str | None] = mapped_column(Text, nullable=True)
    dias_por_semana: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)


class RegistroViaje(Base):
    __tablename__ = "registros_viajes"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_no_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_no_patologicos.id", ondelete="CASCADE"))
    lugar: Mapped[str] = mapped_column(Text)
    fecha_viaje: Mapped[date | None] = mapped_column(Date, nullable=True)
    duracion: Mapped[str | None] = mapped_column(Text, nullable=True)
    motivo: Mapped[str | None] = mapped_column(Text, nullable=True)


class ActividadFisica(Base):
    __tablename__ = "actividades_fisicas"
    __table_args__ = (
        CheckConstraint(
            "horas_por_semana >= 0 "
            "AND MOD(horas_por_semana * 2, 1) = 0",
            name="ck_actividades_fisicas_horas_por_semana",
        ),
    )

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_no_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_no_patologicos.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(Text)
    dias_por_semana: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    horas_por_semana: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    enfoque: Mapped[str | None] = mapped_column(Text, nullable=True)
    nota: Mapped[str | None] = mapped_column(Text, nullable=True)


class AntecedentePatologico(Base):
    __tablename__ = "antecedentes_patologicos"

    id: Mapped[uuid.UUID] = _columna_id()
    expediente_id: Mapped[uuid.UUID] = _columna_expediente()
    no_aplica: Mapped[bool] = _columna_no_aplica()
    tiene_enfermedades_personales: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    toma_medicamentos: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    ha_tenido_hospitalizaciones: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    ha_tenido_traumatismos: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    ha_tenido_transfusiones: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    alergias: Mapped[str | None] = mapped_column(Text, nullable=True)
    otros_patologicos: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    enfermedades_personales: Mapped[list["EnfermedadPersonal"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    medicamentos_actuales: Mapped[list["MedicamentoActual"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    hospitalizaciones: Mapped[list["Hospitalizacion"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    traumatismos: Mapped[list["Traumatismo"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)
    transfusiones: Mapped[list["Transfusion"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class EnfermedadPersonal(Base):
    __tablename__ = "enfermedades_personales"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_patologicos.id", ondelete="CASCADE"))
    nombre_enfermedad: Mapped[str] = mapped_column(Text)
    fecha_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    medicamentos_recetados: Mapped[str | None] = mapped_column(Text, nullable=True)
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)


class MedicamentoActual(Base):
    __tablename__ = "medicamentos_actuales"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_patologicos.id", ondelete="CASCADE"))
    nombre_generico: Mapped[str] = mapped_column(Text)
    forma_presentacion: Mapped[str | None] = mapped_column(Text, nullable=True)
    concentracion: Mapped[str | None] = mapped_column(Text, nullable=True)
    via_administracion: Mapped[str | None] = mapped_column(Text, nullable=True)
    dosis_cantidad: Mapped[str | None] = mapped_column(Text, nullable=True)
    dosis_frecuencia: Mapped[str | None] = mapped_column(Text, nullable=True)
    dosis_duracion: Mapped[str | None] = mapped_column(Text, nullable=True)


class Hospitalizacion(Base):
    __tablename__ = "hospitalizaciones"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_patologicos.id", ondelete="CASCADE"))
    ano_aproximado: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    causa: Mapped[str] = mapped_column(Text)
    complicaciones: Mapped[str | None] = mapped_column(Text, nullable=True)


class Traumatismo(Base):
    __tablename__ = "traumatismos"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_patologicos.id", ondelete="CASCADE"))
    ano_aproximado: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    causa: Mapped[str] = mapped_column(Text)
    complicaciones: Mapped[str | None] = mapped_column(Text, nullable=True)


class Transfusion(Base):
    __tablename__ = "transfusiones"

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_patologico_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_patologicos.id", ondelete="CASCADE"))
    ano_aproximado: Mapped[int] = mapped_column(SmallInteger)
    mes_aproximado: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)


class AntecedenteFamiliar(Base):
    __tablename__ = "antecedentes_familiares"

    id: Mapped[uuid.UUID] = _columna_id()
    expediente_id: Mapped[uuid.UUID] = _columna_expediente()
    no_aplica: Mapped[bool] = _columna_no_aplica()
    otros_familiares: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    enfermedades_familiares: Mapped[list["EnfermedadFamiliar"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class EnfermedadFamiliar(Base):
    __tablename__ = "enfermedades_familiares"
    __table_args__ = (
        UniqueConstraint("antecedente_familiar_id", "sistema", "enfermedad"),
        CheckConstraint(
            "enfermedad <> 'Otro' OR "
            "(nombre_otro IS NOT NULL AND btrim(nombre_otro) <> '')",
            name="ck_ef_nombre_otro",
        ),
        CheckConstraint(
            "cardinality(portadores) >= 1 "
            "AND array_position(portadores, NULL) IS NULL "
            "AND portadores <@ ARRAY['Padre', 'Madre', 'Abuelos', "
            "'Tíos', 'Hermanos', 'Otros']::text[]",
            name="ck_ef_portadores",
        ),
    )

    id: Mapped[uuid.UUID] = _columna_id()
    antecedente_familiar_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("antecedentes_familiares.id", ondelete="CASCADE"))
    sistema: Mapped[str] = mapped_column(Text)
    enfermedad: Mapped[str] = mapped_column(Text)
    nombre_otro: Mapped[str | None] = mapped_column(Text, nullable=True)
    portadores: Mapped[list[str]] = mapped_column(ARRAY(Text))


class AntecedenteGinecologico(Base):
    __tablename__ = "antecedentes_ginecologicos"

    id: Mapped[uuid.UUID] = _columna_id()
    expediente_id: Mapped[uuid.UUID] = _columna_expediente()
    no_aplica: Mapped[bool] = _columna_no_aplica()
    edad_menarca: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    fecha_ultima_menstruacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    embarazos: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    partos: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    cesareas: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    abortos: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    metodo_anticonceptivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    fecha_inicio_anticonceptivo: Mapped[date | None] = mapped_column(Date, nullable=True)
    otros_ginecologicos: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
