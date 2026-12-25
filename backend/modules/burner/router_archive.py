from fastapi import APIRouter

from backend.modules.burner.router_archive_merge import router as merge_router
from backend.modules.burner.router_archive_ops import router as ops_router

router = APIRouter()
router.include_router(ops_router)
router.include_router(merge_router)
