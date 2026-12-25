import re
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.config import FILES_DIR
from backend.core.task_queue import task_manager
from backend.modules.burner.schemas import ArchiveRequest, ExtractRequest
from backend.modules.burner.worker_archive import (
    archive_and_split_worker,
    extract_archive_worker,
)
from backend.modules.storage.storage_utils import (
    ensure_user_root_dirs,
    get_request_user_info,
    resolve_user_data_path,
)

router = APIRouter()

@router.post("/archive")
async def start_archive(payload: ArchiveRequest, request: Request):
    _, safe_user, _ = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    source = resolve_user_data_path(payload.source_path, request)
    if not source.exists():
        raise HTTPException(status_code=404, detail="Исходный файл или папка не найдены")

    output_dir = source.parent
    iso_output_dir = (FILES_DIR / safe_user).resolve()

    try:
        task = await task_manager.submit_task(
            device="archiver",
            task_type="archive",
            description=f"Архивация {source.name} → {payload.archive_name}",
            worker_coro=lambda item: archive_and_split_worker(
                item,
                source,
                output_dir,
                payload.archive_name,
                payload.archive_format,
                payload.compression_level,
                payload.split_size_mb,
                payload.pack_volumes_to_iso,
                iso_output_dir=iso_output_dir,
            ),
        )
        record_audit(
            request,
            action="storage_archive",
            target=payload.source_path,
            details=f"Archive: {payload.archive_name} ({payload.archive_format})",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.post("/extract")
async def start_extract(payload: ExtractRequest, request: Request):
    source = resolve_user_data_path(payload.source_path, request)
    if not source.exists() or not source.is_file():
        raise HTTPException(status_code=404, detail="Исходный файл архива не найден")

    raw_folder = (payload.target_folder or "").strip()
    if not raw_folder:
        base_name = re.sub(r"\.(7z|zip|rar|tar|gz|tgz|bz2|xz)(\.\d+)?$", "", source.name, flags=re.IGNORECASE)
        raw_folder = f"{base_name or source.stem}_extracted"

    clean_folder = re.sub(r"[^\w.\-() ]", "_", Path(raw_folder).name)
    if not clean_folder or clean_folder in (".", ".."):
        raise HTTPException(status_code=400, detail="Некорректное имя папки для распаковки")

    dest_dir = (source.parent / clean_folder).resolve()
    if dest_dir.parent != source.parent:
        raise HTTPException(status_code=400, detail="Недопустимая директория распаковки")

    try:
        task = await task_manager.submit_task(
            device="archiver",
            task_type="extract",
            description=f"Распаковка {source.name} → {clean_folder}/",
            worker_coro=lambda item: extract_archive_worker(item, source, dest_dir),
        )
        record_audit(
            request,
            action="storage_extract",
            target=payload.source_path,
            details=f"To: {clean_folder}/",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
