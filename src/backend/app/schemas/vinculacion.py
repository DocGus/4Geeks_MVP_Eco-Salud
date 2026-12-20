from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import (
    ALFABETO_SANARTE,
    LONGITUD_IDENTIFICADOR_SANARTE,
)
from app.models.enums import EstadoVinculacion, RolUsuario


class VinculacionCrear(BaseModel):
    identificador_sanarte: str = Field(
        min_length=LONGITUD_IDENTIFICADOR_SANARTE,
        max_length=LONGITUD_IDENTIFICADOR_SANARTE,
    )

    @field_validator("identificador_sanarte", mode="before")
    @classmethod
    def normalizar_identificador(cls, valor: str) -> str:
        if isinstance(valor, str):
            valor = valor.strip().upper()
            if any(c not in ALFABETO_SANARTE for c in valor):
                raise ValueError(
                    "El identificador SanArte contiene caracteres inválidos."
                )
        return valor


class VinculacionResponder(BaseModel):
    aceptar: bool


class ContraparteRespuesta(BaseModel):
    nombre: str
    identificador_sanarte: str


class VinculacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    estado: EstadoVinculacion
    fecha_solicitud: datetime
    fecha_respuesta: datetime | None
    contraparte: ContraparteRespuesta
    mi_rol: RolUsuario
