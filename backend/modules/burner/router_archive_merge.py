import re
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.config import DATA_DIR
from backend.core.license_manager import require_feature
from backend.core.task_queue import task_manager
from backend.modules.burner.merge_validator import parse_and_validate_volumes
from backend.modules.burner.schemas import MergeVolumesRequest
from backend.modules.burner.worker_merge import worker_merge_volumes
from backend.modules.storage.storage_utils import (
    ensure_user_root_dirs,
    get_request_user_info,
    resolve_user_data_path,
)

router = APIRouter()

@router.post("/merge-volumes")
async def merge_archive_volumes_endpoint(payload: MergeVolumesRequest, request: Request):
    require_feature("archive_merge")
    _, safe_user, _ = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    resolved_volumes: list[Path] = []
    for raw_p in payload.paths:
        resolved_volumes.append(resolve_user_data_path(raw_p, request))

    try:
        suggested_name, sorted_vols = parse_and_validate_volumes(resolved_volumes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    clean_out_name = re.sub(r"[^\w.\-() ]", "_", Path(payload.output_name.strip() or suggested_name).name)
    if not clean_out_name or clean_out_name.startswith("."):
        raise HTTPException(status_code=400, detail="Некорректное имя выходного файла")

    target_dir = sorted_vols[0].parent
    rel_dir_path = target_dir.relative_to(DATA_DIR.resolve()).as_posix()
    resolve_user_data_path(rel_dir_path, request)

    output_path = (target_dir / clean_out_name).resolve()
    if output_path.parent != target_dir.resolve():
        raise HTTPException(status_code=400, detail="Недопустимый путь сохранения")
    if output_path.exists():
        raise HTTPException(status_code=409, detail=f"Файл '{clean_out_name}' уже существует")

    try:
        task = await task_manager.submit_task(
            device="archiver",
            task_type="archive_merge",
            description=f"Склейка томов ({len(sorted_vols)} шт.) → {clean_out_name}",
            worker_coro=lambda item: worker_merge_volumes(
                item,
                sorted_vols,
                output_path,
                payload.extract_after,
            ),
        )
        record_audit(
            request,
            action="archive_merge",
            target=clean_out_name,
            details=f"Volumes: {len(sorted_vols)}, extract: {payload.extract_after}",
        )
        return {"status": "started", "task": task.to_dict()}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
