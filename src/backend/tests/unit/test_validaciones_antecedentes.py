from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import CheckConstraint

from app.db.base import Base
from app.models.antecedentes import ActividadFisica, EnfermedadFamiliar
from app.schemas.antecedentes import (
    ActividadFisicaEntrada,
    EnfermedadFamiliarEntrada,
)


def crear_enfermedad_familiar(**cambios) -> dict:
    return {
        "sistema": "Cardiovascular",
        "enfermedad": "Hipertensión",
        "nombre_otro": None,
        "portadores": ["Padre"],
        **cambios,
    }


@pytest.mark.parametrize(
    "horas",
    [None, Decimal(0), Decimal("0.5"), Decimal("2.5")],
)
def test_horas_actividad_fisica_acepta_nulos_no_negativos_en_pasos_de_media_hora(
    horas,
):
    entrada = ActividadFisicaEntrada(tipo="Natación", horas_por_semana=horas)
    assert entrada.horas_por_semana == horas


@pytest.mark.parametrize("horas", [Decimal("-0.5"), Decimal("0.1"), Decimal("1.2")])
def test_horas_actividad_fisica_rechaza_negativos_y_valores_fuera_del_incremento(
    horas,
):
    with pytest.raises(ValidationError):
        ActividadFisicaEntrada(tipo="Natación", horas_por_semana=horas)


def test_enfermedad_otro_acepta_descripcion_no_vacia():
    entrada = EnfermedadFamiliarEntrada(
        **crear_enfermedad_familiar(enfermedad="Otro", nombre_otro="Cardiopatía")
    )
    assert entrada.nombre_otro == "Cardiopatía"


@pytest.mark.parametrize("nombre_otro", [None, "", "   ", "\t  "])
def test_enfermedad_otro_rechaza_nombre_nulo_o_solo_espacios(nombre_otro):
    with pytest.raises(ValidationError):
        EnfermedadFamiliarEntrada(
            **crear_enfermedad_familiar(enfermedad="Otro", nombre_otro=nombre_otro)
        )


def test_otra_enfermedad_permite_nombre_otro_nulo():
    entrada = EnfermedadFamiliarEntrada(**crear_enfermedad_familiar(nombre_otro=None))
    assert entrada.nombre_otro is None


@pytest.mark.parametrize(
    "portadores",
    [["Padre"], ["Madre", "Abuelos", "Tíos", "Hermanos", "Otros"]],
)
def test_portadores_acepta_uno_o_mas_valores_del_catalogo(portadores):
    entrada = EnfermedadFamiliarEntrada(
        **crear_enfermedad_familiar(portadores=portadores)
    )
    assert entrada.portadores == portadores


@pytest.mark.parametrize(
    "portadores",
    [[], [None], [""], ["   "], ["Padre", " "], ["Vecino"]],
)
def test_portadores_rechaza_lista_vacia_nulos_blancos_y_valores_fuera_del_catalogo(
    portadores,
):
    with pytest.raises(ValidationError):
        EnfermedadFamiliarEntrada(
            **crear_enfermedad_familiar(portadores=portadores)
        )


def obtener_check(tabla, nombre):
    return next(
        constraint
        for constraint in Base.metadata.tables[tabla].constraints
        if isinstance(constraint, CheckConstraint) and constraint.name == nombre
    )


def test_metadata_declara_las_tres_check_con_los_nombres_estables():
    assert str(obtener_check(
        "actividades_fisicas", "ck_actividades_fisicas_horas_por_semana"
    ).sqltext) == (
        "horas_por_semana >= 0 AND MOD(horas_por_semana * 2, 1) = 0"
    )
    assert str(obtener_check(
        "enfermedades_familiares", "ck_ef_nombre_otro"
    ).sqltext) == (
        "enfermedad <> 'Otro' OR "
        "(nombre_otro IS NOT NULL AND btrim(nombre_otro) <> '')"
    )
    assert str(obtener_check(
        "enfermedades_familiares", "ck_ef_portadores"
    ).sqltext) == (
        "cardinality(portadores) >= 1 "
        "AND array_position(portadores, NULL) IS NULL "
        "AND portadores <@ ARRAY['Padre', 'Madre', 'Abuelos', "
        "'Tíos', 'Hermanos', 'Otros']::text[]"
    )


def test_horas_actividad_fisica_conserva_numeric_4_1_nullable():
    columna = ActividadFisica.__table__.c.horas_por_semana
    assert columna.nullable is True
    assert (columna.type.precision, columna.type.scale) == (4, 1)


def test_enfermedad_otro_conserva_nombre_otro_nullable_en_el_modelo():
    assert EnfermedadFamiliar.__table__.c.nombre_otro.nullable is True
