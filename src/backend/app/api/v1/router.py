
from fastapi import APIRouter

from app.api.v1.endpoints.antecedentes import router as antecedentes_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.expedientes import router as expedientes_router
from app.api.v1.endpoints.usuarios import router as usuarios_router
from app.api.v1.endpoints.vinculaciones import router as vinculaciones_router

router = APIRouter(prefix="/api/v1")
router.include_router(auth_router)
router.include_router(usuarios_router)
router.include_router(vinculaciones_router)
router.include_router(expedientes_router)
router.include_router(antecedentes_router)
