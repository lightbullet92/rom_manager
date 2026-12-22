from fastapi import APIRouter

from backend.modules.burner.router_iso_storage import router as iso_storage_router
from backend.modules.burner.router_iso_upload import router as iso_upload_router

router = APIRouter()

router.include_router(iso_upload_router)
router.include_router(iso_storage_router)
