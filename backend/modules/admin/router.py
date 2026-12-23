from fastapi import APIRouter

from backend.modules.admin.router_audit import router as audit_router
from backend.modules.admin.router_branding import router as branding_router
from backend.modules.admin.router_license import router as license_router
from backend.modules.admin.router_settings import router as settings_router
from backend.modules.admin.router_system import router as system_router
from backend.modules.admin.router_update import router as update_router
from backend.modules.admin.router_users import router as users_router

router = APIRouter(prefix="/api/admin", tags=["Administration"])

router.include_router(settings_router)
router.include_router(users_router)
router.include_router(audit_router)
router.include_router(system_router)
router.include_router(update_router)
router.include_router(branding_router)
router.include_router(license_router)
