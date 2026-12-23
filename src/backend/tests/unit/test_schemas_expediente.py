import pytest
from pydantic import ValidationError

from app.models.enums import EstadoExpediente
from app.schemas.expediente import (
    ResolverRevisionEntrada,
    SolicitarCorreccionEntrada,
)


def test_resolver_revision_acepta_aprobacion_sin_comentario():
    entrada = ResolverRevisionEntrada(aprobar=True)

    assert entrada.aprobar is True
    assert entrada.comentario is None


def test_resolver_revision_acepta_correccion_con_comentario():
    entrada = ResolverRevisionEntrada(
        aprobar=False,
        comentario="  Falta información familiar.  ",
    )

    assert entrada.aprobar is False
    assert entrada.comentario == "  Falta información familiar.  "


@pytest.mark.parametrize(
    "comentario",
    [None, "", "   "],
)
def test_resolver_revision_exige_comentario_al_rechazar(comentario):
    with pytest.raises(
        ValidationError,
        match="comentario es obligatorio",
    ):
        ResolverRevisionEntrada(
            aprobar=False,
            comentario=comentario,
        )


def test_resolver_revision_rechaza_comentario_excesivo():
    with pytest.raises(ValidationError):
        ResolverRevisionEntrada(
            aprobar=True,
            comentario="x" * 2001,
        )


def test_solicitar_correccion_limpia_motivo():
    entrada = SolicitarCorreccionEntrada(
        motivo="  Falta información personal.  "
    )

    assert entrada.motivo == "Falta información personal."


@pytest.mark.parametrize("motivo", ["", "   "])
def test_solicitar_correccion_rechaza_motivo_vacio(motivo):
    with pytest.raises(ValidationError):
        SolicitarCorreccionEntrada(motivo=motivo)


def test_solicitar_correccion_rechaza_motivo_excesivo():
    with pytest.raises(ValidationError):
        SolicitarCorreccionEntrada(motivo="x" * 2001)


def test_estados_expediente_disponibles():
    assert {estado.value for estado in EstadoExpediente} == {
        "vacio",
        "en_progreso",
        "en_revision",
        "aprobado",
        "confirmado",
    }
