from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.antecedentes import (
    ActividadFisicaEntrada,
    AntecedenteNoPatologicoEntrada,
    EnfermedadFamiliarEntrada,
)


@pytest.mark.parametrize(
    "horas",
    [Decimal(0), Decimal("0.5"), Decimal(1), Decimal("2.5")],
)
def test_actividad_fisica_acepta_horas_validas(horas):
    actividad = ActividadFisicaEntrada(
        tipo="Caminar",
        horas_por_semana=horas,
    )

    assert actividad.horas_por_semana == horas


@pytest.mark.parametrize(
    "horas",
    [Decimal("-0.5"), Decimal("0.25"), Decimal("1.2")],
)
def test_actividad_fisica_rechaza_horas_invalidas(horas):
    with pytest.raises(ValidationError):
        ActividadFisicaEntrada(
            tipo="Caminar",
            horas_por_semana=horas,
        )


def test_antecedente_no_patologico_inicia_con_listas_vacias():
    antecedente = AntecedenteNoPatologicoEntrada()

    assert antecedente.no_aplica is False
    assert antecedente.registros_educacion == []
    assert antecedente.actividades_economicas == []
    assert antecedente.registros_viajes == []
    assert antecedente.actividades_fisicas == []


def test_enfermedad_familiar_acepta_portador_valido():
    enfermedad = EnfermedadFamiliarEntrada(
        sistema="Cardiovascular",
        enfermedad="Hipertensión",
        portadores=["Padre", "Madre"],
    )

    assert enfermedad.portadores == ["Padre", "Madre"]


def test_enfermedad_familiar_exige_portador():
    with pytest.raises(ValidationError):
        EnfermedadFamiliarEntrada(
            sistema="Cardiovascular",
            enfermedad="Hipertensión",
            portadores=[],
        )


def test_enfermedad_familiar_otro_exige_nombre():
    with pytest.raises(
        ValidationError,
        match="nombre_otro es obligatorio",
    ):
        EnfermedadFamiliarEntrada(
            sistema="Otro",
            enfermedad="Otro",
            portadores=["Padre"],
        )


def test_enfermedad_familiar_otro_acepta_nombre():
    enfermedad = EnfermedadFamiliarEntrada(
        sistema="Otro",
        enfermedad="Otro",
        nombre_otro="Enfermedad hereditaria",
        portadores=["Abuelos"],
    )

    assert enfermedad.nombre_otro == "Enfermedad hereditaria"


def test_antecedente_patologico_inicia_con_listas_vacias():
    from app.schemas.antecedentes import AntecedentePatologicoEntrada

    antecedente = AntecedentePatologicoEntrada()

    assert antecedente.no_aplica is False
    assert antecedente.enfermedades_personales == []
    assert antecedente.medicamentos_actuales == []
    assert antecedente.hospitalizaciones == []
    assert antecedente.traumatismos == []
    assert antecedente.transfusiones == []


def test_antecedente_ginecologico_permite_no_aplica():
    from app.schemas.antecedentes import AntecedenteGinecologicoEntrada

    antecedente = AntecedenteGinecologicoEntrada(no_aplica=True)

    assert antecedente.no_aplica is True
    assert antecedente.embarazos is None


def test_transfusion_exige_ano():
    from app.schemas.antecedentes import TransfusionEntrada

    with pytest.raises(ValidationError):
        TransfusionEntrada()


def test_transfusion_acepta_ano_y_mes():
    from app.schemas.antecedentes import TransfusionEntrada

    transfusion = TransfusionEntrada(
        ano_aproximado=2020,
        mes_aproximado=6,
    )

    assert transfusion.ano_aproximado == 2020
    assert transfusion.mes_aproximado == 6
