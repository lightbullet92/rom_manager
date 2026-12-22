from fastapi import APIRouter

from backend.modules.auth.router_login import router as login_router
from backend.modules.auth.router_register import router as register_router

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

router.include_router(login_router)
router.include_router(register_router)
