from datetime import datetime
from fastapi import APIRouter, HTTPException, Request

from backend.modules.storage.storage_utils import (
    ALLOWED_ROOTS,
    ARCHIVE_PATTERN,
    DATA_DIR,
    get_request_user_info,
    resolve_user_data_path,
)

router = APIRouter()

@router.get("/browse")
async def browse_directory(request: Request, path: str = "mounts"):
    _, safe_user, is_admin = get_request_user_info(request)
    target = resolve_user_data_path(path, request)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail="Директория не найдена")

    rel_current = target.relative_to(DATA_DIR).as_posix()

    if is_admin:
        top_roots = set(ALLOWED_ROOTS)
    else:
        top_roots = {f"files/{safe_user}", f"mounts/{safe_user}"}

    parent_rel = None
    if rel_current not in top_roots:
        parent_rel = target.parent.relative_to(DATA_DIR).as_posix()

    entries = []
    try:
        items = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет прав на чтение директории")

    for item in items:
        if item.name.startswith("."):
            continue
        try:
            stat = item.stat()
            is_dir = item.is_dir()
            entries.append({
                "name": item.name,
                "path": item.relative_to(DATA_DIR).as_posix(),
                "is_dir": is_dir,
                "size_bytes": 0 if is_dir else stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "is_iso": (not is_dir) and item.suffix.lower() in {".iso", ".img", ".bin"},
                "is_archive": (not is_dir) and bool(ARCHIVE_PATTERN.search(item.name)),
            })
        except OSError:
            continue

    return {
        "current_path": rel_current,
        "parent_path": parent_rel,
        "entries": entries,
    }
