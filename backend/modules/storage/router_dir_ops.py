from pathlib import Path
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.modules.storage.schemas import MkdirRequest, RenameRequest
from backend.modules.storage.storage_utils import DATA_DIR, resolve_user_data_path

router = APIRouter()

def is_protected_system_dir(target: Path) -> bool:
    """Запрещает удаление/переименование корней files, mounts, папок пользователей и точек монтирования."""
    rel_parts = target.relative_to(DATA_DIR).parts
    if not rel_parts:
        return True
    if rel_parts[0] == "files" and len(rel_parts) <= 2:
        return True
    if rel_parts[0] == "mounts" and len(rel_parts) <= 3:
        return True
    return False

@router.post("/mkdir")
async def make_directory(payload: MkdirRequest, request: Request):
    target = resolve_user_data_path(payload.path, request)
    rel_parts = target.relative_to(DATA_DIR).parts
    if rel_parts[0] == "mounts" and len(rel_parts) <= 3:
        raise HTTPException(status_code=403, detail="Создавать папки в mounts можно только внутри подключённой шары")

    if target.exists():
        raise HTTPException(status_code=409, detail="Папка или файл уже существует")
    try:
        target.mkdir(parents=True, exist_ok=False)
        rel = target.relative_to(DATA_DIR).as_posix()
        record_audit(request, action="storage_mkdir", target=rel)
        return {"status": "created", "path": rel}
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Не удалось создать папку: {e}")

@router.post("/rename")
async def rename_item(payload: RenameRequest, request: Request):
    """Переименовывает файл или директорию внутри персонального пространства."""
    source = resolve_user_data_path(payload.path, request)
    if is_protected_system_dir(source):
        raise HTTPException(status_code=403, detail="Нельзя переименовать системную директорию или точку монтирования")
    if not source.exists():
        raise HTTPException(status_code=404, detail="Объект не найден")

    clean_new_name = Path(payload.new_name.strip()).name
    if not clean_new_name or clean_new_name in (".", ".."):
        raise HTTPException(status_code=400, detail="Некорректное новое имя")

    target = (source.parent / clean_new_name).resolve()
    if target.parent != source.parent:
        raise HTTPException(status_code=400, detail="Недопустимое имя файла или папки")
    if target == source:
        return {"status": "unchanged", "path": source.relative_to(DATA_DIR).as_posix()}
    if target.exists():
        raise HTTPException(status_code=409, detail="Файл или папка с таким именем уже существует")

    try:
        source.rename(target)
        new_rel = target.relative_to(DATA_DIR).as_posix()
        record_audit(
            request,
            action="storage_rename",
            target=payload.path,
            details=f"→ {clean_new_name}",
        )
        return {"status": "renamed", "path": new_rel}
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Ошибка переименования: {e}")
