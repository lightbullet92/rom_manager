from fastapi import APIRouter

from backend.modules.storage.router_files import router as files_router
from backend.modules.storage.router_mounts import router as mounts_router

router = APIRouter(prefix="/api/storage", tags=["Storage & Network Mounts"])

router.include_router(mounts_router)
router.include_router(files_router)
