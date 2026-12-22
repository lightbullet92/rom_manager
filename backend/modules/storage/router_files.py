from fastapi import APIRouter

from backend.modules.storage.router_browse import router as browse_router
from backend.modules.storage.router_manage import router as manage_router

router = APIRouter()

router.include_router(browse_router)
router.include_router(manage_router)
