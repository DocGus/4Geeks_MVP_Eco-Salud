import pytest
from pydantic import ValidationError

from app.schemas.vinculacion import VinculacionCrear, VinculacionResponder


def test_identificador_se_normaliza():
    vinculacion = VinculacionCrear(identificador_sanarte="  abcdef2345  ")

    assert vinculacion.identificador_sanarte == "ABCDEF2345"


@pytest.mark.parametrize(
    "identificador",
    [
        "ABCDE12345",
        "ABCDO23456",
        "ABCDEF234!",
        "ABCDEF234",
        "ABCDEF23456",
    ],
)
def test_identificador_invalido_es_rechazado(identificador):
    with pytest.raises(ValidationError):
        VinculacionCrear(identificador_sanarte=identificador)


def test_respuesta_acepta_valor_booleano():
    respuesta = VinculacionResponder(aceptar=True)

    assert respuesta.aceptar is True


def test_respuesta_rechaza_valor_no_booleano():
    with pytest.raises(ValidationError):
        VinculacionResponder(aceptar="no-es-un-booleano")
