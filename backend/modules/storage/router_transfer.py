import re
from pathlib import Path
from typing import List
import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from backend.core.audit import record_audit
from backend.modules.storage.storage_utils import DATA_DIR, resolve_user_data_path

router = APIRouter()

@router.get("/download")
async def download_storage_file(path: str, request: Request):
    target = resolve_user_data_path(path, request)
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Файл не найден")
    return FileResponse(path=target, filename=target.name, media_type="application/octet-stream")

@router.post("/upload")
async def upload_storage_files(
    request: Request,
    path: str = Form(...),
    files: List[UploadFile] = File(...),
):
    """Загружает один или несколько файлов в указанную директорию проводника."""
    target_dir = resolve_user_data_path(path, request)
    if not target_dir.exists() or not target_dir.is_dir():
        raise HTTPException(status_code=404, detail="Целевая директория не найдена")

    rel_parts = target_dir.relative_to(DATA_DIR).parts
    if rel_parts[0] == "mounts" and len(rel_parts) <= 2:
        raise HTTPException(status_code=400, detail="Выберите подключенную сетевую папку внутри mounts/")

    if not files:
        raise HTTPException(status_code=400, detail="Файлы не выбраны")

    uploaded_names: list[str] = []
    try:
        for upload in files:
            if not upload.filename:
                continue
            clean_name = re.sub(r"[^\w.\-() ]", "_", Path(upload.filename).name)
            if not clean_name or clean_name in (".", ".."):
                continue

            dest_file = (target_dir / clean_name).resolve()
            if dest_file.parent != target_dir.resolve():
                continue
            if dest_file.exists():
                raise HTTPException(status_code=409, detail=f"Файл {clean_name} уже существует")

            async with aiofiles.open(dest_file, "wb") as out_f:
                while chunk := await upload.read(1024 * 1024):
                    await out_f.write(chunk)
            await upload.close()
            uploaded_names.append(clean_name)

        rel_dir = target_dir.relative_to(DATA_DIR).as_posix()
        record_audit(
            request,
            action="storage_upload",
            target=rel_dir,
            details=f"Files ({len(uploaded_names)}): {', '.join(uploaded_names[:5])}",
        )
        return {"status": "uploaded", "count": len(uploaded_names), "files": uploaded_names}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения файла: {e}")
