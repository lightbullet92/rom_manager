from fastapi import APIRouter

from backend.modules.burner.router_archive import router as archive_router
from backend.modules.burner.router_checksum import router as checksum_router
from backend.modules.burner.router_disc import router as disc_router
from backend.modules.burner.router_iso import router as iso_router

router = APIRouter(prefix="/api/burner", tags=["Burner & Ripper"])

router.include_router(disc_router)
router.include_router(iso_router)
router.include_router(archive_router)
router.include_router(checksum_router)
