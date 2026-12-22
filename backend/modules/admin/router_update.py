import asyncio
import os
import tempfile
from pathlib import Path
import aiofiles
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, UploadFile

from backend.core.audit import record_audit
from backend.core.task_queue import task_manager
from backend.modules.admin.system_updater import (
    apply_git_update,
    apply_tar_release_update,
    get_git_update_status,
)
from backend.modules.auth.dependencies import require_admin

router = APIRouter(dependencies=[Depends(require_admin)])

def _ensure_no_active_tasks() -> None:
    if task_manager.is_device_busy("iso-builder") or task_manager.is_device_busy("archiver"):
        raise HTTPException(status_code=409, detail="Невозможно обновить систему во время выполнения фоновых задач")
    for t in task_manager.get_all_tasks():
        if t.get("status") in ("pending", "running"):
            raise HTTPException(status_code=409, detail="Дождитесь завершения всех активных задач перед обновлением")

async def _delayed_service_restart() -> None:
    await asyncio.sleep(1.2)
    await asyncio.create_subprocess_exec("sudo", "/usr/bin/systemctl", "restart", "rom_man.service")

@router.get("/system/update/status")
async def check_system_updates(fetch: bool = False):
    return await get_git_update_status(fetch_remote=fetch)

@router.post("/system/update/git")
async def run_git_system_update(request: Request, background_tasks: BackgroundTasks):
    _ensure_no_active_tasks()
    try:
        res = await apply_git_update()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    record_audit(request, action="system_update_git", target="repository", details=f"v{res.get('version')} ({res.get('commit')})")
    background_tasks.add_task(_delayed_service_restart)
    return res

@router.post("/system/update/upload")
async def run_tar_system_update(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    _ensure_no_active_tasks()
    if not file.filename or not (file.filename.endswith(".tar.gz") or file.filename.endswith(".tgz")):
        raise HTTPException(status_code=400, detail="Поддерживаются только архивы .tar.gz или .tgz")

    fd, tmp_path_str = tempfile.mkstemp(prefix="rom_release_", suffix=".tar.gz")
    os.close(fd)
    tmp_path = Path(tmp_path_str)

    try:
        async with aiofiles.open(tmp_path, "wb") as out_f:
            while chunk := await file.read(1024 * 1024):
                await out_f.write(chunk)
        await file.close()

        res = await apply_tar_release_update(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

    record_audit(request, action="system_update_tar", target=file.filename, details=f"v{res.get('version')}")
    background_tasks.add_task(_delayed_service_restart)
    return res
