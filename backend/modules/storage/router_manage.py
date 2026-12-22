from fastapi import APIRouter

from backend.modules.storage.router_dir_ops import router as dir_ops_router
from backend.modules.storage.router_item_ops import router as item_ops_router

router = APIRouter()

router.include_router(dir_ops_router)
router.include_router(item_ops_router)
