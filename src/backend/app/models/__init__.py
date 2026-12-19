from app.models.antecedentes import (
    ActividadEconomica,
    ActividadFisica,
    AntecedenteFamiliar,
    AntecedenteGinecologico,
    AntecedenteNoPatologico,
    AntecedentePatologico,
    EnfermedadFamiliar,
    EnfermedadPersonal,
    Hospitalizacion,
    MedicamentoActual,
    RegistroEducacion,
    RegistroViaje,
    Transfusion,
    Traumatismo,
)
from app.models.expedientes import EventoExpediente, Expediente
from app.models.usuarios import (
    PerfilEstudiante,
    PerfilProfesional,
    SolicitudReactivacion,
    Usuario,
)
from app.models.vinculaciones import (
    VinculacionEstudiantePaciente,
    VinculacionProfesionalEstudiante,
)

__all__ = [
    "ActividadEconomica",
    "ActividadFisica",
    "AntecedenteFamiliar",
    "AntecedenteGinecologico",
    "AntecedenteNoPatologico",
    "AntecedentePatologico",
    "EnfermedadFamiliar",
    "EnfermedadPersonal",
    "EventoExpediente",
    "Expediente",
    "Hospitalizacion",
    "MedicamentoActual",
    "PerfilEstudiante",
    "PerfilProfesional",
    "RegistroEducacion",
    "RegistroViaje",
    "SolicitudReactivacion",
    "Transfusion",
    "Traumatismo",
    "Usuario",
    "VinculacionEstudiantePaciente",
    "VinculacionProfesionalEstudiante",
]
