import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.models.enums import EstadoExpediente, RolUsuario
from app.services import antecedentes_service


def ejecutar(corutina):
    return asyncio.run(corutina)


def usuario(rol, activo=True):
    return SimpleNamespace(
        id=uuid4(),
        rol=rol,
        esta_activo=activo,
    )


def expediente(estado):
    return SimpleNamespace(
        id=uuid4(),
        paciente_id=uuid4(),
        estado=estado,
    )


@pytest.mark.parametrize(
    ("rol", "estado", "permitido"),
    [
        (RolUsuario.ESTUDIANTE, EstadoExpediente.vacio, False),
        (RolUsuario.ESTUDIANTE, EstadoExpediente.en_progreso, True),
        (RolUsuario.ESTUDIANTE, EstadoExpediente.en_revision, True),
        (RolUsuario.ESTUDIANTE, EstadoExpediente.aprobado, True),
        (RolUsuario.ESTUDIANTE, EstadoExpediente.confirmado, True),
        (RolUsuario.PROFESIONAL, EstadoExpediente.vacio, False),
        (RolUsuario.PROFESIONAL, EstadoExpediente.en_progreso, False),
        (RolUsuario.PROFESIONAL, EstadoExpediente.en_revision, True),
        (RolUsuario.PROFESIONAL, EstadoExpediente.aprobado, True),
        (RolUsuario.PROFESIONAL, EstadoExpediente.confirmado, True),
        (RolUsuario.PACIENTE, EstadoExpediente.vacio, False),
        (RolUsuario.PACIENTE, EstadoExpediente.en_progreso, False),
        (RolUsuario.PACIENTE, EstadoExpediente.en_revision, False),
        (RolUsuario.PACIENTE, EstadoExpediente.aprobado, True),
        (RolUsuario.PACIENTE, EstadoExpediente.confirmado, True),
        (RolUsuario.ADMINISTRADOR, EstadoExpediente.aprobado, False),
    ],
)
def test_matriz_permisos_lectura(rol, estado, permitido):
    registro = expediente(estado)
    actor = usuario(rol)

    if permitido:
        antecedentes_service._validar_lectura(registro, actor)
    else:
        with pytest.raises(
            antecedentes_service.ErrorExpediente
        ) as error:
            antecedentes_service._validar_lectura(registro, actor)

        assert error.value.estado == 403


@pytest.mark.parametrize(
    "estado",
    [
        EstadoExpediente.vacio,
        EstadoExpediente.en_revision,
        EstadoExpediente.aprobado,
        EstadoExpediente.confirmado,
    ],
)
def test_estudiante_no_edita_fuera_de_en_progreso(estado):
    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(estado)

    with pytest.raises(
        antecedentes_service.ErrorExpediente
    ) as error:
        antecedentes_service._validar_edicion(registro, actor)

    assert error.value.estado == 409


def test_estudiante_puede_editar_en_progreso():
    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(EstadoExpediente.en_progreso)

    antecedentes_service._validar_edicion(registro, actor)


@pytest.mark.parametrize(
    "rol",
    [
        RolUsuario.ADMINISTRADOR,
        RolUsuario.PROFESIONAL,
        RolUsuario.PACIENTE,
    ],
)
def test_otros_roles_no_pueden_editar(rol):
    actor = usuario(rol)
    registro = expediente(EstadoExpediente.en_progreso)

    with pytest.raises(
        antecedentes_service.ErrorExpediente
    ) as error:
        antecedentes_service._validar_edicion(registro, actor)

    assert error.value.estado == 403


def test_guardado_solicita_bloqueo_de_expediente(monkeypatch):
    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(EstadoExpediente.en_progreso)

    sesion = SimpleNamespace(
        scalar=AsyncMock(return_value=registro),
    )

    monkeypatch.setattr(
        antecedentes_service,
        "_tiene_acceso",
        AsyncMock(return_value=True),
    )

    resultado = ejecutar(
        antecedentes_service._obtener_expediente_autorizado(
            sesion,
            registro.id,
            actor,
            bloquear=True,
        )
    )

    assert resultado is registro
    consulta = sesion.scalar.await_args.args[0]
    sql = str(
        consulta.compile(dialect=postgresql.dialect())
    )

    assert "FOR UPDATE" in sql


def test_lectura_no_solicita_bloqueo_de_expediente(monkeypatch):
    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(EstadoExpediente.en_progreso)

    sesion = SimpleNamespace(
        scalar=AsyncMock(return_value=registro),
    )

    monkeypatch.setattr(
        antecedentes_service,
        "_tiene_acceso",
        AsyncMock(return_value=True),
    )

    resultado = ejecutar(
        antecedentes_service._obtener_expediente_autorizado(
            sesion,
            registro.id,
            actor,
        )
    )

    assert resultado is registro
    consulta = sesion.scalar.await_args.args[0]
    sql = str(
        consulta.compile(dialect=postgresql.dialect())
    )

    assert "FOR UPDATE" not in sql


def test_administrador_no_puede_obtener_expediente_clinico():
    actor = usuario(RolUsuario.ADMINISTRADOR)
    sesion = SimpleNamespace(
        scalar=AsyncMock(return_value=expediente(
            EstadoExpediente.aprobado
        )),
    )

    with pytest.raises(
        antecedentes_service.ErrorExpediente
    ) as error:
        ejecutar(
            antecedentes_service._obtener_expediente_autorizado(
                sesion,
                uuid4(),
                actor,
            )
        )

    assert error.value.estado == 403
    sesion.scalar.assert_awaited_once()


def test_limpiar_categoria_elimina_datos_y_colecciones():
    from app.models.antecedentes import AntecedenteNoPatologico

    registro = AntecedenteNoPatologico(
        expediente_id=uuid4(),
        no_aplica=True,
        sexo="Femenino",
        consume_tabaco=True,
        registros_educacion=[],
    )

    antecedentes_service._limpiar_categoria(
        registro,
        antecedentes_service._CONFIGURACION["no_patologico"][1],
    )

    assert registro.no_aplica is True
    assert registro.sexo is None
    assert registro.consume_tabaco is False
    assert registro.registros_educacion == []


def test_guardar_categoria_no_aplica_limpia_y_confirma(monkeypatch):
    from app.schemas.antecedentes import AntecedenteGinecologicoEntrada

    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(EstadoExpediente.en_progreso)

    sesion = SimpleNamespace(
        add=lambda objeto: None,
        flush=AsyncMock(),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    monkeypatch.setattr(
        antecedentes_service,
        "_obtener_expediente_autorizado",
        AsyncMock(return_value=registro),
    )
    monkeypatch.setattr(
        antecedentes_service,
        "_obtener_categoria",
        AsyncMock(return_value=None),
    )

    datos = AntecedenteGinecologicoEntrada(
        no_aplica=True,
        embarazos=2,
        partos=1,
    )

    resultado = ejecutar(
        antecedentes_service.guardar_categoria(
            sesion,
            registro.id,
            actor,
            "ginecologico",
            datos,
        )
    )

    assert resultado["no_aplica"] is True
    assert resultado["embarazos"] is None
    assert resultado["partos"] is None
    sesion.flush.assert_awaited_once()
    sesion.commit.assert_awaited_once()
    sesion.rollback.assert_not_awaited()


def test_guardar_categoria_reemplaza_coleccion(monkeypatch):
    from app.models.antecedentes import AntecedenteNoPatologico
    from app.schemas.antecedentes import AntecedenteNoPatologicoEntrada

    actor = usuario(RolUsuario.ESTUDIANTE)
    registro = expediente(EstadoExpediente.en_progreso)

    from app.models.antecedentes import RegistroEducacion

    antecedente = AntecedenteNoPatologico(
        expediente_id=registro.id,
        registros_educacion=[
            RegistroEducacion(
                nivel="Secundaria",
                institucion="Institución anterior",
            )
        ],
    )

    sesion = SimpleNamespace(
        add=lambda objeto: None,
        flush=AsyncMock(),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    monkeypatch.setattr(
        antecedentes_service,
        "_obtener_expediente_autorizado",
        AsyncMock(return_value=registro),
    )
    monkeypatch.setattr(
        antecedentes_service,
        "_obtener_categoria",
        AsyncMock(return_value=antecedente),
    )

    datos = AntecedenteNoPatologicoEntrada(
        registros_educacion=[
            {
                "nivel": "Universidad",
                "institucion": "Institución de prueba",
            }
        ]
    )

    resultado = ejecutar(
        antecedentes_service.guardar_categoria(
            sesion,
            registro.id,
            actor,
            "no_patologico",
            datos,
        )
    )

    assert len(resultado["registros_educacion"]) == 1
    assert (
        resultado["registros_educacion"][0]["nivel"]
        == "Universidad"
    )
    sesion.flush.assert_awaited_once()
    sesion.commit.assert_awaited_once()
def test_limpiar_categoria_nueva_reinicia_booleanos():
    from app.models.antecedentes import AntecedentePatologico

    registro = AntecedentePatologico(
        expediente_id=uuid4(),
        no_aplica=True,
    )

    relaciones = antecedentes_service._CONFIGURACION["patologico"][1]

    antecedentes_service._limpiar_categoria(
        registro,
        relaciones,
    )

    assert registro.no_aplica is True
    assert registro.tiene_enfermedades_personales is False
    assert registro.toma_medicamentos is False
    assert registro.ha_tenido_hospitalizaciones is False
    assert registro.ha_tenido_traumatismos is False
    assert registro.ha_tenido_transfusiones is False

def test_limpiar_categoria_elimina_registros_secundarios_existentes():
    from app.models.antecedentes import (
        AntecedenteFamiliar,
        AntecedenteNoPatologico,
        AntecedentePatologico,
        EnfermedadFamiliar,
        EnfermedadPersonal,
        RegistroEducacion,
    )

    id_no_patologico = uuid4()
    no_patologico = AntecedenteNoPatologico(
        id=id_no_patologico,
        expediente_id=uuid4(),
        no_aplica=True,
        registros_educacion=[
            RegistroEducacion(
                antecedente_no_patologico_id=id_no_patologico,
                nivel="Universidad",
            )
        ],
    )

    id_patologico = uuid4()
    patologico = AntecedentePatologico(
        id=id_patologico,
        expediente_id=uuid4(),
        no_aplica=True,
        enfermedades_personales=[
            EnfermedadPersonal(
                antecedente_patologico_id=id_patologico,
                nombre_enfermedad="Asma",
            )
        ],
    )

    id_familiar = uuid4()
    familiar = AntecedenteFamiliar(
        id=id_familiar,
        expediente_id=uuid4(),
        no_aplica=True,
        enfermedades_familiares=[
            EnfermedadFamiliar(
                antecedente_familiar_id=id_familiar,
                sistema="Respiratorio",
                enfermedad="Asma",
                portadores=["Madre"],
            )
        ],
    )

    casos = [
        (no_patologico, "no_patologico"),
        (patologico, "patologico"),
        (familiar, "familiar"),
    ]

    for registro, categoria in casos:
        relaciones = antecedentes_service._CONFIGURACION[categoria][1]
        antecedentes_service._limpiar_categoria(registro, relaciones)

        for relacion in relaciones:
            assert getattr(registro, relacion) == []
