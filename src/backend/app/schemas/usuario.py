from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import EstadoSolicitud, RolUsuario, TipoInactivacion


def _normalizar_correo(valor: str) -> str:
    return valor.strip().lower()


class UsuarioRegistro(BaseModel):
    correo_electronico: str
    contrasena: str = Field(min_length=8)
    primer_nombre: str = Field(min_length=1, max_length=120)
    primer_apellido: str = Field(min_length=1, max_length=120)
    fecha_nacimiento: date
    rol: RolUsuario
    identificador_oficial: str | None = Field(default=None, max_length=120)

    @field_validator("correo_electronico", mode="before")
    @classmethod
    def normalizar_correo(cls, valor: str) -> str:
        return valor.strip().lower()

    @field_validator(
        "primer_nombre", "primer_apellido", "identificador_oficial", mode="before"
    )
    @classmethod
    def limpiar_texto(cls, valor: str | None) -> str | None:
        return valor.strip() if isinstance(valor, str) else valor

    @model_validator(mode="after")
    def validar_registro(self) -> "UsuarioRegistro":
        hoy = date.today()
        edad = (
            hoy.year
            - self.fecha_nacimiento.year
            - (
                (hoy.month, hoy.day)
                < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
            )
        )
        if edad < 18:
            raise ValueError("El registro requiere tener 18 años cumplidos o más.")
        if self.rol is RolUsuario.ADMINISTRADOR:
            raise ValueError(
                "El rol ADMINISTRADOR no está disponible en el registro público."
            )
        if (
            self.rol in {RolUsuario.PROFESIONAL, RolUsuario.ESTUDIANTE}
            and not self.identificador_oficial
        ):
            raise ValueError("identificador_oficial es obligatorio para este rol.")
        return self


class AdministradorCrear(BaseModel):
    correo_electronico: str
    contrasena: str = Field(min_length=8)
    primer_nombre: str = Field(min_length=1, max_length=120)
    primer_apellido: str = Field(min_length=1, max_length=120)
    fecha_nacimiento: date

    @field_validator("correo_electronico", mode="before")
    @classmethod
    def normalizar_correo(cls, valor: str) -> str:
        return _normalizar_correo(valor)

    @model_validator(mode="after")
    def validar_edad(self) -> "AdministradorCrear":
        hoy = date.today()
        edad = (
            hoy.year
            - self.fecha_nacimiento.year
            - (
                (hoy.month, hoy.day)
                < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
            )
        )
        if edad < 18:
            raise ValueError("El registro requiere tener 18 años cumplidos o más.")
        return self


class UsuarioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    identificador_sanarte: str
    correo_electronico: str
    primer_nombre: str
    primer_apellido: str
    fecha_nacimiento: date
    rol: RolUsuario
    esta_activo: bool
    tipo_inactivacion: TipoInactivacion | None


class UsuarioAdministrativo(UsuarioRespuesta):
    fecha_inactivacion: datetime | None = None


class InactivacionEntrada(BaseModel):
    motivo: str | None = Field(default=None, max_length=500)


class SolicitudReactivacionCrear(BaseModel):
    mensaje: str | None = Field(default=None, max_length=500)


class SolicitudReactivacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: UUID
    mensaje: str | None
    estado: EstadoSolicitud
    resuelto_por: UUID | None
    fecha_resolucion: datetime | None
    creado_en: datetime


class ResolucionReactivacion(BaseModel):
    aprobar: bool = True


class ValidacionProfesionalEntrada(BaseModel):
    identificador_oficial: str | None = Field(default=None, max_length=120)
