
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from app.api.health import router as health_router
from app.api.v1.router import router as api_v1_router
from app.core.exceptions import registrar_manejadores_excepciones
from app.db.session import motor


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Administra el ciclo de vida del motor de base de datos existente."""
    try:
        yield
    finally:
        await motor.dispose()


app = FastAPI(
    title="API de SanArte",
    description="API de SanArte para la gestión de antecedentes de salud.",
    version="0.1.0",
    docs_url=None,
    openapi_tags=[
        {
            "name": "Salud",
            "description": (
                "Comprobación del estado del servidor y de la disponibilidad "
                "de PostgreSQL."
            ),
        }
    ],
    lifespan=lifespan,
)


@app.get("/docs", include_in_schema=False)
async def documentacion_swagger() -> HTMLResponse:
    """Swagger UI con selector de tema claro y oscuro."""
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
    ).body.decode("utf-8")

    personalizacion = """
    <style>
        #sanarte-theme-toggle {
            position: fixed;
            top: 12px;
            right: 20px;
            z-index: 10000;
            padding: 10px 16px;
            border: 1px solid #64748b;
            border-radius: 8px;
            background: #ffffff;
            color: #172033;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
        }

        html[data-sanarte-theme="dark"] body {
            background: #111827;
            color: #e5e7eb;
        }

        html[data-sanarte-theme="dark"] .swagger-ui {
            color: #e5e7eb;
        }

        html[data-sanarte-theme="dark"] .swagger-ui .info,
        html[data-sanarte-theme="dark"] .swagger-ui .opblock-tag,
        html[data-sanarte-theme="dark"] .swagger-ui .model-title,
        html[data-sanarte-theme="dark"] .swagger-ui .parameter__name,
        html[data-sanarte-theme="dark"] .swagger-ui .response-col_description,
        html[data-sanarte-theme="dark"] .swagger-ui .response-col_status {
            color: #e5e7eb;
        }

        html[data-sanarte-theme="dark"] .swagger-ui .scheme-container,
        html[data-sanarte-theme="dark"] .swagger-ui section.models,
        html[data-sanarte-theme="dark"] .swagger-ui .model-box,
        html[data-sanarte-theme="dark"] .swagger-ui .opblock-body {
            background: #1f2937;
            color: #e5e7eb;
        }

        html[data-sanarte-theme="dark"] .swagger-ui .opblock-summary {
            color: #f9fafb;
        }

        html[data-sanarte-theme="dark"] .swagger-ui input,
        html[data-sanarte-theme="dark"] .swagger-ui textarea,
        html[data-sanarte-theme="dark"] .swagger-ui select {
            background: #374151;
            color: #f9fafb;
            border-color: #64748b;
        }

        html[data-sanarte-theme="dark"] .swagger-ui table thead tr td,
        html[data-sanarte-theme="dark"] .swagger-ui table thead tr th {
            color: #e5e7eb;
            border-color: #4b5563;
        }

        html[data-sanarte-theme="dark"] .swagger-ui .markdown p,
        html[data-sanarte-theme="dark"] .swagger-ui .renderedMarkdown p {
            color: #d1d5db;
        }

        html[data-sanarte-theme="dark"] #sanarte-theme-toggle {
            background: #374151;
            color: #f9fafb;
            border-color: #9ca3af;
        }
    </style>

    <script>
        (() => {
            const storageKey = "sanarte-swagger-theme";
            const root = document.documentElement;

            let theme = localStorage.getItem(storageKey) || "light";

            function applyTheme() {
                root.dataset.sanarteTheme = theme;

                const button = document.getElementById(
                    "sanarte-theme-toggle"
                );

                if (button) {
                    button.textContent = theme === "dark"
                        ? "☀️ Modo claro"
                        : "🌙 Modo oscuro";
                }
            }

            document.addEventListener("DOMContentLoaded", () => {
                const button = document.createElement("button");

                button.id = "sanarte-theme-toggle";
                button.type = "button";
                button.setAttribute(
                    "aria-label",
                    "Cambiar tema de Swagger"
                );

                button.addEventListener("click", () => {
                    theme = theme === "dark" ? "light" : "dark";
                    localStorage.setItem(storageKey, theme);
                    applyTheme();
                });

                document.body.appendChild(button);
                applyTheme();
            });
        })();
    </script>
    """

    html = html.replace("</body>", f"{personalizacion}</body>")
    return HTMLResponse(content=html)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)

app.include_router(health_router)
app.include_router(api_v1_router)
registrar_manejadores_excepciones(app)
