from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PortadorFamiliar = Literal[
    "Padre",
    "Madre",
    "Abuelos",
    "Tíos",
    "Hermanos",
    "Otros",
]


class ModeloBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# ANTECEDENTES NO PATOLÓGICOS
# ============================================================


class RegistroEducacionEntrada(ModeloBase):
    nivel: str
    institucion: str | None = None
    titulo_obtenido: str | None = None
    ano: int | None = None
    notas: str | None = None


class ActividadEconomicaEntrada(ModeloBase):
    tipo_empleo: str
    sector: str | None = None
    sector_otro: str | None = None
    puesto: str | None = None
    dias_por_semana: int | None = None


class RegistroViajeEntrada(ModeloBase):
    lugar: str
    fecha_viaje: date | None = None
    duracion: str | None = None
    motivo: str | None = None


class ActividadFisicaEntrada(ModeloBase):
    tipo: str
    dias_por_semana: int | None = None
    horas_por_semana: Decimal | None = None
    enfoque: str | None = None
    nota: str | None = None

    @field_validator("horas_por_semana")
    @classmethod
    def validar_horas_por_semana(cls, valor: Decimal | None) -> Decimal | None:
        if valor is not None and (
            valor < 0 or valor % Decimal("0.5") != 0
        ):
            raise ValueError(
                "horas_por_semana debe ser mayor o igual a cero "
                "y múltiplo de 0.5"
            )
        return valor


class AntecedenteNoPatologicoEntrada(ModeloBase):
    no_aplica: bool = False

    sexo: str | None = None
    tipo_sangre: str | None = None
    grupo_etnico: str | None = None

    nacimiento_pais: str | None = None
    nacimiento_estado: str | None = None
    nacimiento_ciudad: str | None = None
    nacimiento_barrio: str | None = None
    nacimiento_calle: str | None = None
    nacimiento_numero_exterior_interior: str | None = None
    nacimiento_codigo_postal: str | None = None
    nacimiento_otra_informacion: str | None = None

    residencia_pais: str | None = None
    residencia_estado: str | None = None
    residencia_ciudad: str | None = None
    residencia_barrio: str | None = None
    residencia_calle: str | None = None
    residencia_numero_exterior_interior: str | None = None
    residencia_codigo_postal: str | None = None
    residencia_otra_informacion: str | None = None

    nacionalidad: str | None = None
    idiomas: list[str] | None = None
    estado_civil: str | None = None
    tipo_vivienda: str | None = None
    cohabitantes: list[str] | None = None
    dependientes: list[str] | None = None
    pasatiempos: str | None = None
    religiones: list[str] | None = None

    club_deportivo: bool = False
    eventos_culturales: bool = False
    reuniones_sociales: bool = False
    voluntariado: bool = False
    actividades_sociales_notas: str | None = None
    viajes_recientes_notas: str | None = None

    realiza_ejercicio: bool = False
    ejercicio_notas: str | None = None

    higiene: str | None = None
    tiene_tatuajes: bool = False
    zonas_tatuajes: list[str] | None = None
    tiene_perforaciones: bool = False
    zonas_perforaciones: list[str] | None = None

    consume_tabaco: bool = False
    frecuencia_tabaco: str | None = None
    dias_tabaco_semana: int | None = None
    cantidad_tabaco: str | None = None

    consume_alcohol: bool = False
    tipo_alcohol: str | None = None
    frecuencia_alcohol: str | None = None
    dias_alcohol_semana: int | None = None
    cantidad_alcohol: str | None = None

    consume_drogas: bool = False
    tipo_droga: str | None = None
    frecuencia_drogas: str | None = None
    dias_drogas_semana: int | None = None
    cantidad_drogas: str | None = None

    adicciones: str | None = None
    otros_habitos: str | None = None

    comidas_al_dia: int | None = None
    suplementos_dieta: str | None = None
    alimentos_preferidos: str | None = None
    alimentos_evitados: str | None = None

    registros_educacion: list[RegistroEducacionEntrada] = Field(
        default_factory=list
    )
    actividades_economicas: list[ActividadEconomicaEntrada] = Field(
        default_factory=list
    )
    registros_viajes: list[RegistroViajeEntrada] = Field(
        default_factory=list
    )
    actividades_fisicas: list[ActividadFisicaEntrada] = Field(
        default_factory=list
    )


# ============================================================
# ANTECEDENTES PATOLÓGICOS
# ============================================================


class EnfermedadPersonalEntrada(ModeloBase):
    nombre_enfermedad: str
    fecha_inicio: date | None = None
    medicamentos_recetados: str | None = None
    notas: str | None = None


class MedicamentoActualEntrada(ModeloBase):
    nombre_generico: str
    forma_presentacion: str | None = None
    concentracion: str | None = None
    via_administracion: str | None = None
    dosis_cantidad: str | None = None
    dosis_frecuencia: str | None = None
    dosis_duracion: str | None = None


class HospitalizacionEntrada(ModeloBase):
    ano_aproximado: int | None = None
    causa: str
    complicaciones: str | None = None


class TraumatismoEntrada(ModeloBase):
    ano_aproximado: int | None = None
    causa: str
    complicaciones: str | None = None


class TransfusionEntrada(ModeloBase):
    ano_aproximado: int
    mes_aproximado: int | None = None


class AntecedentePatologicoEntrada(ModeloBase):
    no_aplica: bool = False

    tiene_enfermedades_personales: bool = False
    toma_medicamentos: bool = False
    ha_tenido_hospitalizaciones: bool = False
    ha_tenido_traumatismos: bool = False
    ha_tenido_transfusiones: bool = False
    alergias: str | None = None
    otros_patologicos: str | None = None

    enfermedades_personales: list[EnfermedadPersonalEntrada] = Field(
        default_factory=list
    )
    medicamentos_actuales: list[MedicamentoActualEntrada] = Field(
        default_factory=list
    )
    hospitalizaciones: list[HospitalizacionEntrada] = Field(
        default_factory=list
    )
    traumatismos: list[TraumatismoEntrada] = Field(
        default_factory=list
    )
    transfusiones: list[TransfusionEntrada] = Field(
        default_factory=list
    )


# ============================================================
# ANTECEDENTES FAMILIARES
# ============================================================


class EnfermedadFamiliarEntrada(ModeloBase):
    sistema: str
    enfermedad: str
    nombre_otro: str | None = None
    portadores: list[PortadorFamiliar] = Field(min_length=1)

    @model_validator(mode="after")
    def validar_datos_enfermedad_familiar(self):
        if self.enfermedad == "Otro" and (
            self.nombre_otro is None or not self.nombre_otro.strip()
        ):
            raise ValueError(
                "nombre_otro es obligatorio y no puede estar vacío "
                "cuando enfermedad es 'Otro'"
            )
        return self


class AntecedenteFamiliarEntrada(ModeloBase):
    no_aplica: bool = False
    otros_familiares: str | None = None

    enfermedades_familiares: list[EnfermedadFamiliarEntrada] = Field(
        default_factory=list
    )


# ============================================================
# ANTECEDENTES GINECOLÓGICOS
# ============================================================


class AntecedenteGinecologicoEntrada(ModeloBase):
    no_aplica: bool = False

    edad_menarca: int | None = None
    fecha_ultima_menstruacion: date | None = None
    embarazos: int | None = None
    partos: int | None = None
    cesareas: int | None = None
    abortos: int | None = None
    metodo_anticonceptivo: str | None = None
    fecha_inicio_anticonceptivo: date | None = None
    otros_ginecologicos: str | None = None


# ============================================================
# RESPUESTAS
# ============================================================


class RegistroEducacionRespuesta(RegistroEducacionEntrada):
    id: UUID
    antecedente_no_patologico_id: UUID


class ActividadEconomicaRespuesta(ActividadEconomicaEntrada):
    id: UUID
    antecedente_no_patologico_id: UUID


class RegistroViajeRespuesta(RegistroViajeEntrada):
    id: UUID
    antecedente_no_patologico_id: UUID


class ActividadFisicaRespuesta(ActividadFisicaEntrada):
    id: UUID
    antecedente_no_patologico_id: UUID


class AntecedenteNoPatologicoRespuesta(AntecedenteNoPatologicoEntrada):
    id: UUID
    expediente_id: UUID
    creado_en: datetime
    actualizado_en: datetime

    registros_educacion: list[RegistroEducacionRespuesta]
    actividades_economicas: list[ActividadEconomicaRespuesta]
    registros_viajes: list[RegistroViajeRespuesta]
    actividades_fisicas: list[ActividadFisicaRespuesta]


class EnfermedadPersonalRespuesta(EnfermedadPersonalEntrada):
    id: UUID
    antecedente_patologico_id: UUID


class MedicamentoActualRespuesta(MedicamentoActualEntrada):
    id: UUID
    antecedente_patologico_id: UUID


class HospitalizacionRespuesta(HospitalizacionEntrada):
    id: UUID
    antecedente_patologico_id: UUID


class TraumatismoRespuesta(TraumatismoEntrada):
    id: UUID
    antecedente_patologico_id: UUID


class TransfusionRespuesta(TransfusionEntrada):
    id: UUID
    antecedente_patologico_id: UUID


class AntecedentePatologicoRespuesta(AntecedentePatologicoEntrada):
    id: UUID
    expediente_id: UUID
    creado_en: datetime
    actualizado_en: datetime

    enfermedades_personales: list[EnfermedadPersonalRespuesta]
    medicamentos_actuales: list[MedicamentoActualRespuesta]
    hospitalizaciones: list[HospitalizacionRespuesta]
    traumatismos: list[TraumatismoRespuesta]
    transfusiones: list[TransfusionRespuesta]


class EnfermedadFamiliarRespuesta(EnfermedadFamiliarEntrada):
    id: UUID
    antecedente_familiar_id: UUID


class AntecedenteFamiliarRespuesta(AntecedenteFamiliarEntrada):
    id: UUID
    expediente_id: UUID
    creado_en: datetime
    actualizado_en: datetime

    enfermedades_familiares: list[EnfermedadFamiliarRespuesta]


class AntecedenteGinecologicoRespuesta(AntecedenteGinecologicoEntrada):
    id: UUID
    expediente_id: UUID
    creado_en: datetime
    actualizado_en: datetime
