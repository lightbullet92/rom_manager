from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from backend.core.audit import record_audit
from backend.core.disc_contents import read_disc_contents
from backend.core.drive_manager import DriveManager
from backend.core.task_queue import task_manager

router = APIRouter(prefix="/api/drives", tags=["Drives"])
drive_manager = DriveManager()

class DriveActionRequest(BaseModel):
    device: str

@router.get("")
async def list_drives():
    drives = await drive_manager.get_drives()
    for d in drives:
        d["is_busy"] = task_manager.is_device_busy(d["path"])
    return {"drives": drives}

@router.get("/contents")
async def get_disc_contents(device: str = Query(..., description="Путь к устройству, например /dev/sr0")):
    if not device.startswith("/dev/sr"):
        raise HTTPException(status_code=400, detail="Некорректное устройство привода")
    if task_manager.is_device_busy(device):
        raise HTTPException(status_code=409, detail="Привод занят выполнением задачи")
    try:
        entries = await read_disc_contents(device)
        return {"device": device, "entries": entries}
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/eject")
async def eject_drive(payload: DriveActionRequest, request: Request):
    if task_manager.is_device_busy(payload.device):
        raise HTTPException(status_code=409, detail="Привод занят выполнением задачи")
    ok, err = await drive_manager.eject(payload.device)
    if not ok:
        raise HTTPException(status_code=400, detail=err or "Не удалось извлечь лоток")
    record_audit(request, action="drive_eject", target=payload.device)
    return {"status": "ejected", "device": payload.device}

@router.post("/load")
async def load_drive(payload: DriveActionRequest, request: Request):
    if task_manager.is_device_busy(payload.device):
        raise HTTPException(status_code=409, detail="Привод занят выполнением задачи")
    ok, err = await drive_manager.load_tray(payload.device)
    if not ok:
        raise HTTPException(status_code=400, detail=err or "Не удалось закрыть лоток")
    record_audit(request, action="drive_load", target=payload.device)
    return {"status": "loaded", "device": payload.device}
