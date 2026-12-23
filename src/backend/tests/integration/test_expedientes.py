import pytest
from sqlalchemy import select

from app.models.enums import EstadoExpediente, EstadoVinculacion
from app.models.expedientes import EventoExpediente, Expediente


async def _crear_cadena_activa(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    administrador = await crear_administrador()

    profesional = await registrar_usuario(
        "PROFESIONAL",
        "profesional.expediente@sanarte.test",
        "CEDULA-EXP-001",
    )
    estudiante = await registrar_usuario(
        "ESTUDIANTE",
        "estudiante.expediente@sanarte.test",
        "MATRICULA-EXP-001",
    )
    paciente = await registrar_usuario(
        "PACIENTE",
        "paciente.expediente@sanarte.test",
    )

    validacion = await cliente_integracion.patch(
        f"/api/v1/usuarios/{profesional['usuario']['id']}/validar-profesional",
        json={},
        headers=administrador["headers"],
    )
    assert validacion.status_code == 200, validacion.text

    solicitud_profesional = await cliente_integracion.post(
        "/api/v1/vinculaciones/profesional-estudiante",
        json={
            "identificador_sanarte": (
                profesional["usuario"]["identificador_sanarte"]
            )
        },
        headers=estudiante["headers"],
    )
    assert solicitud_profesional.status_code == 201

    respuesta_profesional = await cliente_integracion.patch(
        "/api/v1/vinculaciones/profesional-estudiante/"
        f"{solicitud_profesional.json()['id']}/responder",
        json={"aceptar": True},
        headers=profesional["headers"],
    )
    assert respuesta_profesional.status_code == 200
    assert (
        respuesta_profesional.json()["estado"]
        == EstadoVinculacion.activo.value
    )

    solicitud_paciente = await cliente_integracion.post(
        "/api/v1/vinculaciones/estudiante-paciente",
        json={
            "identificador_sanarte": (
                estudiante["usuario"]["identificador_sanarte"]
            )
        },
        headers=paciente["headers"],
    )
    assert solicitud_paciente.status_code == 201

    respuesta_estudiante = await cliente_integracion.patch(
        "/api/v1/vinculaciones/estudiante-paciente/"
        f"{solicitud_paciente.json()['id']}/responder",
        json={"aceptar": True},
        headers=estudiante["headers"],
    )
    assert respuesta_estudiante.status_code == 200
    assert (
        respuesta_estudiante.json()["estado"]
        == EstadoVinculacion.activo.value
    )

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.scalar(
            select(Expediente).where(
                Expediente.paciente_id == paciente["usuario"]["id"]
            )
        )

    assert expediente is not None

    return {
        "administrador": administrador,
        "profesional": profesional,
        "estudiante": estudiante,
        "paciente": paciente,
        "expediente_id": expediente.id,
    }


@pytest.mark.anyio
async def test_ciclo_completo_expediente_persiste_transiciones_e_historial(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    base = f"/api/v1/expedientes/{expediente_id}"

    estudiante = cadena["estudiante"]
    profesional = cadena["profesional"]
    paciente = cadena["paciente"]

    # El expediente comienza vacío.
    detalle = await cliente_integracion.get(
        base,
        headers=estudiante["headers"],
    )
    assert detalle.status_code == 200
    assert detalle.json()["estado"] == EstadoExpediente.vacio.value

    # El estudiante inicia explícitamente la captura.
    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200
    assert inicio.json()["estado"] == EstadoExpediente.en_progreso.value

    # Completa las cuatro categorías mediante la API.
    categorias = (
        "no-patologicos",
        "patologicos",
        "familiares",
        "ginecologicos",
    )

    for categoria in categorias:
        respuesta = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json={"no_aplica": True},
            headers=estudiante["headers"],
        )
        assert respuesta.status_code == 200, respuesta.text
        assert respuesta.json()["no_aplica"] is True

    # Envía el expediente a revisión.
    envio = await cliente_integracion.post(
        f"{base}/enviar-revision",
        headers=estudiante["headers"],
    )
    assert envio.status_code == 200
    assert envio.json()["estado"] == EstadoExpediente.en_revision.value

    # El profesional aprueba.
    aprobacion = await cliente_integracion.post(
        f"{base}/resolver-revision",
        json={"aprobar": True},
        headers=profesional["headers"],
    )
    assert aprobacion.status_code == 200
    assert aprobacion.json()["estado"] == EstadoExpediente.aprobado.value

    # El paciente confirma.
    confirmacion = await cliente_integracion.post(
        f"{base}/confirmar",
        headers=paciente["headers"],
    )
    assert confirmacion.status_code == 200
    assert confirmacion.json()["estado"] == EstadoExpediente.confirmado.value

    # Comprueba el estado final mediante HTTP.
    detalle_final = await cliente_integracion.get(
        base,
        headers=paciente["headers"],
    )
    assert detalle_final.status_code == 200
    assert detalle_final.json()["estado"] == EstadoExpediente.confirmado.value

    # Comprueba el historial mediante HTTP.
    historial = await cliente_integracion.get(
        f"{base}/historial",
        headers=paciente["headers"],
    )
    assert historial.status_code == 200

    eventos_http = historial.json()
    assert len(eventos_http) == 4
    assert [
        evento["estado_destino"] for evento in eventos_http
    ] == [
        EstadoExpediente.en_progreso.value,
        EstadoExpediente.en_revision.value,
        EstadoExpediente.aprobado.value,
        EstadoExpediente.confirmado.value,
    ]

    # Comprueba la persistencia real en PostgreSQL.
    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.get(Expediente, expediente_id)
        eventos_db = (
            await sesion.scalars(
                select(EventoExpediente)
                .where(EventoExpediente.expediente_id == expediente_id)
                .order_by(EventoExpediente.creado_en.asc())
            )
        ).all()

    assert expediente is not None
    assert expediente.estado is EstadoExpediente.confirmado
    assert len(eventos_db) == 4
    assert str(eventos_db[-1].actor_id) == paciente["usuario"]["id"]
@pytest.mark.anyio
async def test_no_permite_enviar_expediente_con_categorias_incompletas(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    estudiante = cadena["estudiante"]
    base = f"/api/v1/expedientes/{expediente_id}"

    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200

    envio = await cliente_integracion.post(
        f"{base}/enviar-revision",
        headers=estudiante["headers"],
    )
    assert envio.status_code == 409

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.get(Expediente, expediente_id)
        eventos = (
            await sesion.scalars(
                select(EventoExpediente).where(
                    EventoExpediente.expediente_id == expediente_id
                )
            )
        ).all()

    assert expediente is not None
    assert expediente.estado == EstadoExpediente.en_progreso
    assert len(eventos) == 1

@pytest.mark.anyio
async def test_profesional_rechaza_expediente_y_registra_comentario(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    estudiante = cadena["estudiante"]
    profesional = cadena["profesional"]
    base = f"/api/v1/expedientes/{expediente_id}"

    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200

    for categoria in (
        "no-patologicos",
        "patologicos",
        "familiares",
        "ginecologicos",
    ):
        respuesta = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json={"no_aplica": True},
            headers=estudiante["headers"],
        )
        assert respuesta.status_code == 200

    envio = await cliente_integracion.post(
        f"{base}/enviar-revision",
        headers=estudiante["headers"],
    )
    assert envio.status_code == 200

    comentario = "Revisar y completar la información de antecedentes."

    rechazo = await cliente_integracion.post(
        f"{base}/resolver-revision",
        json={
            "aprobar": False,
            "comentario": comentario,
        },
        headers=profesional["headers"],
    )

    assert rechazo.status_code == 200
    assert rechazo.json()["estado"] == EstadoExpediente.en_progreso.value

    historial = await cliente_integracion.get(
        f"{base}/historial",
        headers=estudiante["headers"],
    )
    assert historial.status_code == 200

    eventos = historial.json()
    assert len(eventos) == 3
    assert eventos[-1]["estado_origen"] == EstadoExpediente.en_revision.value
    assert eventos[-1]["estado_destino"] == EstadoExpediente.en_progreso.value
    assert eventos[-1]["comentario"] == comentario
    assert eventos[-1]["actor_id"] == profesional["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.get(Expediente, expediente_id)

    assert expediente is not None
    assert expediente.estado == EstadoExpediente.en_progreso


@pytest.mark.anyio
async def test_paciente_solicita_correccion_y_registra_motivo(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    estudiante = cadena["estudiante"]
    profesional = cadena["profesional"]
    paciente = cadena["paciente"]
    base = f"/api/v1/expedientes/{expediente_id}"

    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200

    for categoria in (
        "no-patologicos",
        "patologicos",
        "familiares",
        "ginecologicos",
    ):
        respuesta = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json={"no_aplica": True},
            headers=estudiante["headers"],
        )
        assert respuesta.status_code == 200

    envio = await cliente_integracion.post(
        f"{base}/enviar-revision",
        headers=estudiante["headers"],
    )
    assert envio.status_code == 200

    aprobacion = await cliente_integracion.post(
        f"{base}/resolver-revision",
        json={"aprobar": True},
        headers=profesional["headers"],
    )
    assert aprobacion.status_code == 200

    motivo = "La información familiar requiere una corrección."

    correccion = await cliente_integracion.post(
        f"{base}/solicitar-correccion",
        json={"motivo": motivo},
        headers=paciente["headers"],
    )

    assert correccion.status_code == 200
    assert correccion.json()["estado"] == EstadoExpediente.en_progreso.value

    historial = await cliente_integracion.get(
        f"{base}/historial",
        headers=paciente["headers"],
    )
    assert historial.status_code == 200

    eventos = historial.json()
    assert len(eventos) == 4
    assert eventos[-1]["estado_origen"] == EstadoExpediente.aprobado.value
    assert eventos[-1]["estado_destino"] == EstadoExpediente.en_progreso.value
    assert eventos[-1]["comentario"] == motivo
    assert eventos[-1]["actor_id"] == paciente["usuario"]["id"]

    async with fabrica_sesiones_prueba() as sesion:
        expediente = await sesion.get(Expediente, expediente_id)

    assert expediente is not None
    assert expediente.estado == EstadoExpediente.en_progreso


@pytest.mark.anyio
async def test_administrador_solo_accede_a_datos_administrativos(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    administrador = cadena["administrador"]
    base = f"/api/v1/expedientes/{expediente_id}"

    # Puede consultar el detalle administrativo.
    detalle = await cliente_integracion.get(
        base,
        headers=administrador["headers"],
    )

    assert detalle.status_code == 200
    datos = detalle.json()
    assert datos["id"] == str(expediente_id)
    assert "estado" in datos

    # No debe recibir categorías ni información clínica.
    campos_clinicos = {
        "no_patologicos",
        "patologicos",
        "familiares",
        "ginecologicos",
    }
    assert campos_clinicos.isdisjoint(datos.keys())

    # No puede consultar antecedentes clínicos.
    consulta = await cliente_integracion.get(
        f"{base}/antecedentes/no-patologicos",
        headers=administrador["headers"],
    )
    assert consulta.status_code == 403

    # Tampoco puede modificarlos.
    modificacion = await cliente_integracion.put(
        f"{base}/antecedentes/no-patologicos",
        json={"no_aplica": True},
        headers=administrador["headers"],
    )
    assert modificacion.status_code == 403

    # No puede consultar el historial clínico.
    historial = await cliente_integracion.get(
        f"{base}/historial",
        headers=administrador["headers"],
    )
    assert historial.status_code == 403


@pytest.mark.anyio
async def test_estudiante_guarda_y_consulta_las_cuatro_categorias(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    estudiante = cadena["estudiante"]
    base = f"/api/v1/expedientes/{expediente_id}"

    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200

    payloads = {
        "no-patologicos": {
            "sexo": "Femenino",
            "nacionalidad": "Mexicana",
            "registros_educacion": [
                {
                    "nivel": "Universidad",
                    "institucion": "Universidad de prueba",
                    "titulo_obtenido": "Licenciatura",
                }
            ],
        },
        "patologicos": {
            "tiene_enfermedades_personales": True,
            "alergias": "Alergia de prueba",
            "enfermedades_personales": [
                {
                    "nombre_enfermedad": "Asma",
                    "notas": "Antecedente de prueba",
                }
            ],
        },
        "familiares": {
            "otros_familiares": "Sin observaciones adicionales",
            "enfermedades_familiares": [
                {
                    "sistema": "Respiratorio",
                    "enfermedad": "Asma",
                    "portadores": ["Madre"],
                }
            ],
        },
        "ginecologicos": {
            "edad_menarca": 12,
            "embarazos": 0,
            "partos": 0,
            "cesareas": 0,
            "abortos": 0,
        },
    }

    for categoria, payload in payloads.items():
        guardado = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json=payload,
            headers=estudiante["headers"],
        )
        assert guardado.status_code == 200, guardado.text

        consulta = await cliente_integracion.get(
            f"{base}/antecedentes/{categoria}",
            headers=estudiante["headers"],
        )
        assert consulta.status_code == 200, consulta.text
        assert consulta.json()["no_aplica"] is False

        datos_consultados = consulta.json()

        for campo, valor in payload.items():
            if isinstance(valor, list) and valor and isinstance(valor[0], dict):
                assert len(datos_consultados[campo]) == len(valor)
                for obtenido, esperado in zip(datos_consultados[campo], valor):
                    for clave, valor_esperado in esperado.items():
                        assert obtenido[clave] == valor_esperado
            else:
                assert datos_consultados[campo] == valor


@pytest.mark.anyio
async def test_marcar_no_aplica_limpia_datos_clinicos_y_relaciones(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )

    expediente_id = cadena["expediente_id"]
    estudiante = cadena["estudiante"]
    base = f"/api/v1/expedientes/{expediente_id}"

    inicio = await cliente_integracion.post(
        f"{base}/iniciar",
        headers=estudiante["headers"],
    )
    assert inicio.status_code == 200

    payload = {
        "tiene_enfermedades_personales": True,
        "alergias": "Alergia de prueba",
        "enfermedades_personales": [
            {
                "nombre_enfermedad": "Asma",
                "notas": "Antecedente de prueba",
            }
        ],
    }

    guardado = await cliente_integracion.put(
        f"{base}/antecedentes/patologicos",
        json=payload,
        headers=estudiante["headers"],
    )
    assert guardado.status_code == 200
    assert len(guardado.json()["enfermedades_personales"]) == 1

    limpieza = await cliente_integracion.put(
        f"{base}/antecedentes/patologicos",
        json={"no_aplica": True},
        headers=estudiante["headers"],
    )
    assert limpieza.status_code == 200

    datos = limpieza.json()
    assert datos["no_aplica"] is True
    assert datos["alergias"] is None
    assert datos["tiene_enfermedades_personales"] is False
    assert datos["enfermedades_personales"] == []

    consulta = await cliente_integracion.get(
        f"{base}/antecedentes/patologicos",
        headers=estudiante["headers"],
    )
    assert consulta.status_code == 200
    assert consulta.json()["no_aplica"] is True
    assert consulta.json()["enfermedades_personales"] == []


@pytest.mark.anyio
async def test_bloqueo_edicion_por_rol_y_estado(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )
    base = f"/api/v1/expedientes/{cadena['expediente_id']}"
    ruta = f"{base}/antecedentes/no-patologicos"
    estudiante = cadena["estudiante"]
    profesional = cadena["profesional"]
    paciente = cadena["paciente"]

    inicio = await cliente_integracion.post(
        f"{base}/iniciar", headers=estudiante["headers"]
    )
    assert inicio.status_code == 200

    for categoria in ("no-patologicos", "patologicos", "familiares", "ginecologicos"):
        respuesta = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json={"no_aplica": True},
            headers=estudiante["headers"],
        )
        assert respuesta.status_code == 200

    envio = await cliente_integracion.post(
        f"{base}/enviar-revision", headers=estudiante["headers"]
    )
    assert envio.status_code == 200

    # Estudiante: puede leer, pero no editar en revisión.
    lectura = await cliente_integracion.get(ruta, headers=estudiante["headers"])
    assert lectura.status_code == 200

    edicion = await cliente_integracion.put(
        ruta, json={"nacionalidad": "Mexicana"},
        headers=estudiante["headers"],
    )
    assert edicion.status_code == 409

    # Profesional: puede leer, pero no editar.
    lectura = await cliente_integracion.get(ruta, headers=profesional["headers"])
    assert lectura.status_code == 200

    edicion = await cliente_integracion.put(
        ruta, json={"nacionalidad": "Mexicana"},
        headers=profesional["headers"],
    )
    assert edicion.status_code == 403

    # Paciente: todavía no puede acceder en revisión.
    lectura = await cliente_integracion.get(ruta, headers=paciente["headers"])
    assert lectura.status_code == 403

    edicion = await cliente_integracion.put(
        ruta, json={"nacionalidad": "Mexicana"},
        headers=paciente["headers"],
    )
    assert edicion.status_code == 403


@pytest.mark.anyio
async def test_paciente_lee_despues_de_aprobacion_y_confirmacion(
    cliente_integracion,
    registrar_usuario,
    crear_administrador,
    fabrica_sesiones_prueba,
):
    cadena = await _crear_cadena_activa(
        cliente_integracion,
        registrar_usuario,
        crear_administrador,
        fabrica_sesiones_prueba,
    )
    expediente_id = cadena["expediente_id"]
    base = f"/api/v1/expedientes/{expediente_id}"
    ruta = f"{base}/antecedentes/no-patologicos"

    estudiante = cadena["estudiante"]
    profesional = cadena["profesional"]
    paciente = cadena["paciente"]

    inicio = await cliente_integracion.post(
        f"{base}/iniciar", headers=estudiante["headers"]
    )
    assert inicio.status_code == 200

    for categoria in (
        "no-patologicos",
        "patologicos",
        "familiares",
        "ginecologicos",
    ):
        respuesta = await cliente_integracion.put(
            f"{base}/antecedentes/{categoria}",
            json={"no_aplica": True},
            headers=estudiante["headers"],
        )
        assert respuesta.status_code == 200

    # En revisión, el paciente no puede consultar.
    lectura = await cliente_integracion.get(
        ruta, headers=paciente["headers"]
    )
    assert lectura.status_code == 403

    envio = await cliente_integracion.post(
        f"{base}/enviar-revision", headers=estudiante["headers"]
    )
    assert envio.status_code == 200

    aprobacion = await cliente_integracion.post(
        f"{base}/resolver-revision",
        json={"aprobar": True},
        headers=profesional["headers"],
    )
    assert aprobacion.status_code == 200

    # Aprobado: puede leer, pero no editar.
    lectura = await cliente_integracion.get(
        ruta, headers=paciente["headers"]
    )
    assert lectura.status_code == 200

    edicion = await cliente_integracion.put(
        ruta,
        json={"nacionalidad": "Mexicana"},
        headers=paciente["headers"],
    )
    assert edicion.status_code == 403

    confirmacion = await cliente_integracion.post(
        f"{base}/confirmar", headers=paciente["headers"]
    )
    assert confirmacion.status_code == 200

    # Confirmado: conserva lectura y continúa sin poder editar.
    lectura = await cliente_integracion.get(
        ruta, headers=paciente["headers"]
    )
    assert lectura.status_code == 200

    edicion = await cliente_integracion.put(
        ruta,
        json={"nacionalidad": "Mexicana"},
        headers=paciente["headers"],
    )
    assert edicion.status_code == 403
