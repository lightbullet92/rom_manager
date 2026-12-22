from pathlib import Path
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.task_queue import task_manager
from backend.modules.burner.schemas import ChecksumRequest
from backend.modules.burner.worker_checksum import checksum_worker
from backend.modules.storage.storage_utils import resolve_user_data_path

router = APIRouter()

@router.post("/checksum")
async def start_checksum(payload: ChecksumRequest, request: Request):
    """Запускает фоновый расчёт (и опциональную сверку) SHA256 и MD5 для файла или диска."""
    if payload.target_type == "device":
        if not payload.target.startswith("/dev/sr"):
            raise HTTPException(status_code=400, detail="Некорректное устройство привода")
        target_path = Path(payload.target)
        if not target_path.exists():
            raise HTTPException(status_code=404, detail="Устройство привода не найдено")
        device_lock_key = payload.target
        total_bytes = 0
        desc = f"Расчёт хеша диска {payload.target}"
    else:
        target_path = resolve_user_data_path(payload.target, request)
        if not target_path.exists() or not target_path.is_file():
            raise HTTPException(status_code=404, detail="Файл не найден")
        device_lock_key = "hasher"
        total_bytes = target_path.stat().st_size
        desc = f"Расчёт хеша файла {target_path.name}"

    try:
        task = await task_manager.submit_task(
            device=device_lock_key,
            task_type="checksum",
            description=desc,
            worker_coro=lambda item: checksum_worker(
                item,
                target_path,
                total_bytes,
                payload.expected_hash,
            ),
        )
        record_audit(
            request,
            action="checksum",
            target=payload.target,
            details=f"Expected: {payload.expected_hash[:16]}..." if payload.expected_hash else "Calculate only",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
