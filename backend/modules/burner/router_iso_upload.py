import shutil
import tempfile
from pathlib import Path
from typing import List
import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from backend.core.audit import record_audit
from backend.core.config import TEMP_BUILD_DIR
from backend.core.task_queue import task_manager
from backend.modules.burner.utils import get_safe_target_path
from backend.modules.burner.worker_iso import create_iso_worker

router = APIRouter()
TEMP_BUILD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/create-iso/upload")
async def create_iso_from_upload(
    request: Request,
    iso_name: str = Form(...),
    volume_label: str = Form("ROM_ARCHIVE"),
    files: List[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail="Не выбраны файлы для упаковки в ISO")

    target_iso = get_safe_target_path(iso_name, request)
    staging_dir = Path(tempfile.mkdtemp(dir=TEMP_BUILD_DIR))

    try:
        file_count = 0
        for upload in files:
            if not upload.filename:
                continue
            rel_parts = [p for p in Path(upload.filename).parts if p not in ("", ".", "..", "/", "\\")]
            if not rel_parts:
                continue
            dest_file = staging_dir.joinpath(*rel_parts)
            dest_file.parent.mkdir(parents=True, exist_ok=True)

            async with aiofiles.open(dest_file, "wb") as out:
                while chunk := await upload.read(1024 * 1024):
                    await out.write(chunk)
            await upload.close()
            file_count += 1

        task = await task_manager.submit_task(
            device="iso-builder",
            task_type="build_iso",
            description=f"Сборка ISO → {target_iso.name}",
            worker_coro=lambda item: create_iso_worker(
                item, staging_dir, target_iso, volume_label, cleanup_source=True
            ),
        )
        record_audit(
            request,
            action="build_iso",
            target=target_iso.name,
            details=f"From upload ({file_count} files)",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Ошибка подготовки файлов: {e}")
