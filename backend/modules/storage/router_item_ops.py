import os
import re
import shutil
import aiofiles
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.config import FILES_DIR
from backend.modules.storage.router_dir_ops import is_protected_system_dir
from backend.modules.storage.schemas import CopyIsoRequest
from backend.modules.storage.storage_utils import (
    ensure_user_root_dirs,
    get_request_user_info,
    resolve_user_data_path,
)

router = APIRouter()

@router.delete("/item")
async def delete_item(path: str, request: Request):
    target = resolve_user_data_path(path, request)
    if is_protected_system_dir(target):
        raise HTTPException(
            status_code=403,
            detail="Управление сетевыми шарами и корневыми папками выполняется только через панель «Сетевые папки»",
        )
    if not target.exists():
        raise HTTPException(status_code=404, detail="Объект не найден")

    try:
        if target.is_dir():
            shutil.rmtree(target)
        else:
            os.remove(target)
        record_audit(request, action="storage_delete", target=path)
        return {"status": "deleted", "path": path}
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Ошибка удаления: {e}")

@router.post("/copy-to-files")
async def copy_iso_to_local_files(payload: CopyIsoRequest, request: Request):
    _, safe_user, _ = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    source = resolve_user_data_path(payload.source_path, request)
    if not source.exists() or not source.is_file():
        raise HTTPException(status_code=404, detail="Исходный файл не найден")

    clean_name = re.sub(r"[^\w.\-() ]", "_", source.name)
    user_files_dir = (FILES_DIR / safe_user).resolve()
    dest = (user_files_dir / clean_name).resolve()
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"Файл {clean_name} уже есть в вашей библиотеке образов")

    try:
        async with aiofiles.open(source, "rb") as src_f, aiofiles.open(dest, "wb") as dst_f:
            while chunk := await src_f.read(1024 * 1024):
                await dst_f.write(chunk)
        record_audit(
            request,
            action="iso_copy_from_mount",
            target=f"{safe_user}/{clean_name}",
            details=f"Source: {payload.source_path}",
        )
        return {"status": "copied", "name": clean_name}
    except Exception as e:
        if dest.exists():
            os.remove(dest)
        raise HTTPException(status_code=500, detail=f"Ошибка копирования: {e}")
