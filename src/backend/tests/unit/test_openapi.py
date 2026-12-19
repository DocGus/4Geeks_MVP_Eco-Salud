from fastapi.testclient import TestClient

from app import main


def obtener_openapi():
    with TestClient(main.app) as cliente:
        respuesta = cliente.get("/openapi.json")

    assert respuesta.status_code == 200
    return respuesta.json()


def test_openapi_conserva_titulo_descripcion_y_version():
    especificacion = obtener_openapi()

    assert especificacion["info"] == {
        "title": "API de SanArte",
        "description": "API de SanArte para la gestión de antecedentes de salud.",
        "version": "0.1.0",
    }


def test_openapi_documenta_la_etiqueta_salud():
    especificacion = obtener_openapi()

    assert {
        "name": "Salud",
        "description": (
            "Comprobación del estado del servidor y de la disponibilidad de PostgreSQL."
        ),
    } in especificacion["tags"]


def test_openapi_documenta_health_bajo_la_etiqueta_salud():
    especificacion = obtener_openapi()
    operacion = especificacion["paths"]["/health"]["get"]

    assert operacion["tags"] == ["Salud"]
    assert "summary" in operacion
    assert "description" in operacion


def test_openapi_documenta_respuestas_de_health():
    especificacion = obtener_openapi()
    respuestas = especificacion["paths"]["/health"]["get"]["responses"]

    assert respuestas["200"]["description"] == (
        "La API y PostgreSQL están disponibles."
    )
    assert respuestas["503"]["description"] == "PostgreSQL no está disponible."


def test_docs_y_openapi_responden_correctamente():
    with TestClient(main.app) as cliente:
        respuesta_docs = cliente.get("/docs")
        respuesta_openapi = cliente.get("/openapi.json")

    assert respuesta_docs.status_code == 200
    assert "text/html" in respuesta_docs.headers["content-type"]
    assert respuesta_openapi.status_code == 200
    assert "application/json" in respuesta_openapi.headers["content-type"]
