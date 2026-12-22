from pathlib import Path
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.task_queue import task_manager
from backend.modules.burner.schemas import (
    CreateIsoFromFilesRequest,
    CreateIsoFromSelectionRequest,
)
from backend.modules.burner.utils import get_safe_source_dir, get_safe_target_path
from backend.modules.burner.worker_iso import (
    create_iso_from_selection_worker,
    create_iso_worker,
)
from backend.modules.storage.storage_utils import resolve_user_data_path

router = APIRouter()

@router.post("/create-iso/folder")
async def create_iso_from_folder(payload: CreateIsoFromFilesRequest, request: Request):
    if not payload.source_dir:
        raise HTTPException(status_code=400, detail="Не указан путь к исходной папке")

    source_path = get_safe_source_dir(payload.source_dir, request)
    target_iso = get_safe_target_path(payload.iso_name, request)

    try:
        task = await task_manager.submit_task(
            device="iso-builder",
            task_type="build_iso",
            description=f"Сборка ISO из {payload.source_dir} → {target_iso.name}",
            worker_coro=lambda item: create_iso_worker(
                item, source_path, target_iso, payload.volume_label, cleanup_source=False
            ),
        )
        record_audit(
            request,
            action="build_iso",
            target=target_iso.name,
            details=f"From folder: {payload.source_dir}",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.post("/create-iso/selection")
async def create_iso_from_selection(payload: CreateIsoFromSelectionRequest, request: Request):
    """Собирает единый ISO-образ из списка выбранных файлов и папок проводника."""
    if not payload.items:
        raise HTTPException(status_code=400, detail="Не выбраны файлы или папки")

    resolved_items: list[Path] = []
    for raw_rel in payload.items:
        candidate = resolve_user_data_path(raw_rel, request)
        if not candidate.exists():
            raise HTTPException(status_code=404, detail=f"Объект не найден: {raw_rel}")
        resolved_items.append(candidate)

    target_iso = get_safe_target_path(payload.iso_name, request)

    try:
        task = await task_manager.submit_task(
            device="iso-builder",
            task_type="build_iso",
            description=f"Сборка ISO ({len(resolved_items)} шт.) → {target_iso.name}",
            worker_coro=lambda item: create_iso_from_selection_worker(
                item, resolved_items, target_iso, payload.volume_label
            ),
        )
        record_audit(
            request,
            action="build_iso",
            target=target_iso.name,
            details=f"From selection ({len(resolved_items)} items)",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
