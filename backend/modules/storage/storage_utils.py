import re
from pathlib import Path
from typing import Any, Dict, Tuple

from fastapi import HTTPException, Request

from backend.core.config import DATA_DIR, FILES_DIR, MOUNTS_DIR
from backend.modules.storage.mount_manager import MountManager

mount_manager = MountManager()

ALLOWED_ROOTS = ("files", "mounts")
ARCHIVE_PATTERN = re.compile(r"\.(7z|zip|rar|tar|gz|tgz|bz2|xz)(\.\d+)?$", re.IGNORECASE)


def sanitize_username(username: str) -> str:
    """Преобразует логин пользователя в безопасное имя поддиректории."""
    clean = re.sub(r"[^\w.\-]", "_", username.strip())
    return clean or "anonymous"


def get_request_user_info(request: Request) -> Tuple[str, str, bool]:
    """Возвращает (raw_username, safe_username, is_admin) из текущего запроса."""
    user: Dict[str, Any] = getattr(request.state, "user", None) or {}
    raw_user = str(user.get("username") or "").strip()
    if not raw_user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    is_admin = user.get("role") == "admin"
    return raw_user, sanitize_username(raw_user), is_admin


def ensure_user_root_dirs(safe_user: str) -> None:
    """Создаёт персональные корневые директории пользователя при их отсутствии."""
    (FILES_DIR / safe_user).mkdir(parents=True, exist_ok=True)
    (MOUNTS_DIR / safe_user).mkdir(parents=True, exist_ok=True)


def resolve_user_data_path(raw_path: str, request: Request) -> Path:
    """
    Проверяет и возвращает безопасный Path внутри data/files/<user> или data/mounts/<user>.
    Администратор имеет доступ ко всему дереву data/files и data/mounts.
    """
    _, safe_user, is_admin = get_request_user_info(request)
    ensure_user_root_dirs(safe_user)

    clean = raw_path.strip().lstrip("/\\")
    if clean in ("files", "mounts"):
        if is_admin:
            return (DATA_DIR / clean).resolve()
        return (DATA_DIR / clean / safe_user).resolve()

    parts = Path(clean).parts
    if not parts or parts[0] not in ALLOWED_ROOTS:
        raise HTTPException(status_code=403, detail="Доступ разрешен только к files/ и mounts/")

    root_name = parts[0]
    root_dir = (DATA_DIR / root_name).resolve()

    if not is_admin:
        # Обычный пользователь ограничен своей подпапкой <root>/<safe_user>
        if len(parts) < 2 or parts[1] != safe_user:
            raise HTTPException(status_code=403, detail="Нет доступа к директории другого пользователя")
        user_root = (root_dir / safe_user).resolve()
        candidate = (DATA_DIR / clean).resolve()
        if candidate != user_root and not str(candidate).startswith(str(user_root) + "/"):
            raise HTTPException(status_code=403, detail="Недопустимый путь")
        return candidate

    candidate = (DATA_DIR / clean).resolve()
    if candidate != root_dir and not str(candidate).startswith(str(root_dir) + "/"):
        raise HTTPException(status_code=403, detail="Недопустимый путь")
    return candidate
