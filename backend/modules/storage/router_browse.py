from fastapi import APIRouter

from backend.modules.storage.router_list import router as list_router
from backend.modules.storage.router_transfer import router as transfer_router

router = APIRouter()

router.include_router(list_router)
router.include_router(transfer_router)
