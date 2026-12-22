import os
import re
from datetime import datetime
from pathlib import Path
import aiofiles
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from backend.core.audit import record_audit
from backend.core.config import FILES_DIR
from backend.modules.storage.storage_utils import (
    ensure_user_root_dirs,
    get_request_user_info,
    resolve_user_data_path,
)

router = APIRouter(prefix="/api/files", tags=["ISO Files"])

ALLOWED_IMAGE_EXTS = {".iso", ".img", ".bin", ".cue", ".nrg"}

def _resolve_image_file(filename: str, request: Request) -> Path:
    """Безопасно находит файл образа в персональной папке пользователя или через admin-путь."""
    _, safe_user, is_admin = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    clean = filename.strip().lstrip("/\\")
    if clean.startswith(".") or Path(clean).name.startswith("."):
        raise HTTPException(status_code=404, detail="Файл образа не найден")

    parts = Path(clean).parts
    if len(parts) == 2 and is_admin:
        target = resolve_user_data_path(f"files/{clean}", request)
    else:
        target = (FILES_DIR / safe_user / Path(clean).name).resolve()
        if target.parent != (FILES_DIR / safe_user).resolve():
            raise HTTPException(status_code=400, detail="Недопустимое имя файла")

    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Файл образа не найден")
    return target

@router.get("")
async def list_iso_files(request: Request):
    """Возвращает список доступных ISO-образов с учётом изоляции пользователей."""
    _, safe_user, is_admin = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    files = []
    if is_admin:
        scan_dirs = [
            d for d in sorted(FILES_DIR.iterdir(), key=lambda p: p.name.lower())
            if d.is_dir() and not d.name.startswith(".")
        ]
    else:
        scan_dirs = [(FILES_DIR / safe_user)]

    for folder in scan_dirs:
        if not folder.exists() or not folder.is_dir():
            continue
        owner_name = folder.name
        for item in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
            if item.name.startswith(".") or not item.is_file():
                continue
            if item.suffix.lower() not in ALLOWED_IMAGE_EXTS:
                continue

            try:
                stat = item.stat()
                rel_name = f"{owner_name}/{item.name}" if is_admin else item.name
                display_name = f"[{owner_name}] {item.name}" if is_admin else item.name
                files.append({
                    "name": rel_name,
                    "display_name": display_name,
                    "owner": owner_name,
                    "size_bytes": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                })
            except OSError:
                continue

    return {"files": files}

@router.post("/upload")
async def upload_iso_file(request: Request, file: UploadFile = File(...)):
    """Загружает готовый файл образа в персональную папку пользователя."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Файл не выбран")

    clean_name = re.sub(r"[^\w.\-() ]", "_", Path(file.filename).name)
    if not clean_name or clean_name.startswith("."):
        raise HTTPException(status_code=400, detail="Некорректное имя файла")

    if Path(clean_name).suffix.lower() not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Неподдерживаемый формат файла образа")

    _, safe_user, _ = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)
    user_dir = (FILES_DIR / safe_user).resolve()
    dest = (user_dir / clean_name).resolve()

    if dest.parent != user_dir:
        raise HTTPException(status_code=400, detail="Недопустимое имя файла")
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"Файл {clean_name} уже существует")

    try:
        async with aiofiles.open(dest, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                await out_f.write(chunk)
        await file.close()

        record_audit(request, action="iso_upload", target=f"{safe_user}/{clean_name}")
        return {"status": "uploaded", "name": clean_name}
    except Exception as e:
        if dest.exists():
            os.remove(dest)
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения файла: {e}")

@router.get("/{filename:path}/download")
async def download_iso_file(filename: str, request: Request):
    """Скачивает ISO-образ из библиотеки."""
    target = _resolve_image_file(filename, request)
    return FileResponse(path=target, filename=target.name, media_type="application/octet-stream")

@router.delete("/{filename:path}")
async def delete_iso_file(filename: str, request: Request):
    """Удаляет ISO-образ из библиотеки."""
    target = _resolve_image_file(filename, request)
    try:
        os.remove(target)
        record_audit(request, action="iso_delete", target=filename)
        return {"status": "deleted", "name": filename}
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Ошибка удаления файла: {e}")
