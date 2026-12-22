import asyncio
import re
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, Request

from backend.core.config import FILES_DIR
from backend.modules.storage.storage_utils import (
    ensure_user_root_dirs,
    get_request_user_info,
    resolve_user_data_path,
)

# Максимальные размеры оптических носителей в байтах
CD_MAX_BYTES = 750 * 1024 * 1024
DVD_SINGLE_MAX_BYTES = 4700 * 1000 * 1000
DVD_DL_MAX_BYTES = 8500 * 1000 * 1000
BD_SINGLE_MAX_BYTES = 25000 * 1000 * 1000
BD_DL_MAX_BYTES = 50000 * 1000 * 1000

def get_safe_iso_path(filename: str, request: Request) -> Path:
    """Возвращает путь к ISO-файлу из персональной папки пользователя или по относительному пути data/."""
    _, safe_user, is_admin = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    clean = filename.strip().lstrip("/\\")
    parts = Path(clean).parts
    if parts and parts[0] in ("files", "mounts"):
        target = resolve_user_data_path(clean, request)
    elif len(parts) == 2 and is_admin:
        target = resolve_user_data_path(f"files/{clean}", request)
    else:
        target = (FILES_DIR / safe_user / Path(clean).name).resolve()

    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="ISO-файл не найден")
    return target

def get_safe_target_path(filename: str, request: Request) -> Path:
    """Формирует безопасный путь для нового ISO-файла в персональной папке data/files/<user>/."""
    _, safe_user, _ = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    clean_name = re.sub(r"[^\w.\-]", "_", Path(filename.strip()).name)
    if not clean_name:
        raise HTTPException(status_code=400, detail="Некорректное имя файла")
    if not clean_name.lower().endswith(".iso"):
        clean_name += ".iso"

    user_files = (FILES_DIR / safe_user).resolve()
    target = (user_files / clean_name).resolve()
    if target.parent != user_files:
        raise HTTPException(status_code=400, detail="Недопустимое имя файла")
    if target.exists():
        raise HTTPException(status_code=409, detail=f"Файл {clean_name} уже существует в вашей папке")
    return target

def get_safe_source_dir(rel_dir: str, request: Request) -> Path:
    """Проверяет, что исходная папка находится в разрешённом пространстве пользователя."""
    target = resolve_user_data_path(rel_dir, request)
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail="Исходная папка не найдена")
    return target

async def detect_disc_profile(device: str) -> Optional[str]:
    proc = await asyncio.create_subprocess_exec(
        "dvd+rw-mediainfo", device,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    output = stdout.decode("utf-8", errors="replace")
    match = re.search(r"Mounted Media:\s*[0-9A-Fa-f]+h,\s*([^\r\n]+)", output)
    if match:
        return match.group(1).strip()
    return None

async def detect_media_type(device: str) -> tuple[str, str]:
    """
    Определяет категорию вставленного носителя ('cd', 'dvd', 'bd' или 'unknown')
    и возвращает кортеж (категория, исходный_профиль).
    """
    profile = await detect_disc_profile(device)
    if not profile:
        return "unknown", ""

    upper = profile.upper()
    if "BD" in upper:
        return "bd", profile
    if "DVD" in upper:
        return "dvd", profile
    if "CD" in upper:
        return "cd", profile
    return "unknown", profile
