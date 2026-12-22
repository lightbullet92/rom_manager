from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.task_queue import task_manager
from backend.modules.burner.schemas import BurnRequest, EraseRequest, RipRequest
from backend.modules.burner.utils import get_safe_iso_path, get_safe_target_path
from backend.modules.burner.worker_burn import burn_disc_worker
from backend.modules.burner.worker_erase import erase_disc_worker
from backend.modules.burner.worker_rip import rip_disc_worker

router = APIRouter()


@router.post("/rip")
async def start_rip_disc(payload: RipRequest, request: Request):
    if not payload.device.startswith("/dev/sr"):
        raise HTTPException(status_code=400, detail="Некорректное устройство привода")

    target_path = get_safe_target_path(payload.filename, request)
    try:
        task = await task_manager.submit_task(
            device=payload.device,
            task_type="rip",
            description=f"Снятие ISO с {payload.device} → {target_path.name}",
            worker_coro=lambda item: rip_disc_worker(item, payload.device, target_path, 0),
        )
        record_audit(request, action="disc_rip", target=payload.device, details=f"To: {target_path.name}")
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/burn")
async def start_burn_disc(payload: BurnRequest, request: Request):
    if not payload.device.startswith("/dev/sr"):
        raise HTTPException(status_code=400, detail="Некорректное устройство привода")

    iso_path = get_safe_iso_path(payload.filename, request)
    try:
        task = await task_manager.submit_task(
            device=payload.device,
            task_type="burn",
            description=f"Запись {iso_path.name} на {payload.device}",
            worker_coro=lambda item: burn_disc_worker(
                item, payload.device, iso_path, payload.speed, payload.eject_after
            ),
        )
        record_audit(request, action="disc_burn", target=payload.device, details=f"ISO: {iso_path.name}")
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/erase")
async def start_erase_disc(payload: EraseRequest, request: Request):
    if not payload.device.startswith("/dev/sr"):
        raise HTTPException(status_code=400, detail="Некорректное устройство привода")

    try:
        task = await task_manager.submit_task(
            device=payload.device,
            task_type="erase",
            description=f"Очистка диска ({payload.mode}) в {payload.device}",
            worker_coro=lambda item: erase_disc_worker(
                item, payload.device, payload.mode, payload.eject_after
            ),
        )
        record_audit(request, action="disc_erase", target=payload.device, details=f"Mode: {payload.mode}")
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
