import enum


class RolUsuario(enum.Enum):
    ADMINISTRADOR = "ADMINISTRADOR"
    PROFESIONAL = "PROFESIONAL"
    ESTUDIANTE = "ESTUDIANTE"
    PACIENTE = "PACIENTE"


class TipoInactivacion(enum.Enum):
    PROPIA = "PROPIA"
    CONSECUENTE = "CONSECUENTE"


class EstadoVinculacion(enum.Enum):
    pendiente = "pendiente"
    activo = "activo"
    rechazado = "rechazado"
    cancelado = "cancelado"


class EstadoExpediente(enum.Enum):
    vacio = "vacio"
    en_progreso = "en_progreso"
    en_revision = "en_revision"
    aprobado = "aprobado"
    confirmado = "confirmado"


class EstadoSolicitud(enum.Enum):
    pendiente = "pendiente"
    resuelta = "resuelta"
