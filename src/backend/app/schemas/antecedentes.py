from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

PortadorFamiliar = Literal[
    "Padre",
    "Madre",
    "Abuelos",
    "Tíos",
    "Hermanos",
    "Otros",
]


class ActividadFisicaEntrada(BaseModel):
    tipo: str
    horas_por_semana: Decimal | None = None

    @field_validator("horas_por_semana")
    @classmethod
    def validar_horas_por_semana(cls, valor: Decimal | None) -> Decimal | None:
        if valor is not None and (
            valor < 0 or valor % Decimal("0.5") != 0
        ):
            raise ValueError(
                "horas_por_semana debe ser mayor o igual a cero y múltiplo de 0.5"
            )
        return valor


class EnfermedadFamiliarEntrada(BaseModel):
    sistema: str
    enfermedad: str
    nombre_otro: str | None = None
    portadores: list[PortadorFamiliar] = Field(min_length=1)

    @model_validator(mode="after")
    def validar_datos_enfermedad_familiar(self) -> "EnfermedadFamiliarEntrada":
        if self.enfermedad == "Otro" and (
            self.nombre_otro is None or not self.nombre_otro.strip()
        ):
            raise ValueError(
                "nombre_otro es obligatorio y no puede estar vacío cuando "
                "enfermedad es 'Otro'"
            )
        return self
