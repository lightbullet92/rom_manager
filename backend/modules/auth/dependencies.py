from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, Request

from backend.core.database import get_local_user
from backend.modules.auth.auth_tokens import decode_session_token

SESSION_COOKIE_NAME = "rom_session"

def get_current_user_optional(request: Request) -> Optional[Dict[str, Any]]:
    """Извлекает и проверяет данные пользователя из cookie сессии (если она есть)."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None

    payload = decode_session_token(token)
    if not payload or "username" not in payload:
        return None

    # Для локальных пользователей дополнительно проверяем, что аккаунт активен и роль актуальна
    if payload.get("auth_type") == "local":
        db_user = get_local_user(payload["username"])
        if not db_user or not db_user["is_active"]:
            return None
        payload["role"] = db_user["role"]

    return payload

def require_user(request: Request) -> Dict[str, Any]:
    """Зависимость FastAPI: требует авторизованного пользователя."""
    user = getattr(request.state, "user", None) or get_current_user_optional(request)
    if not user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    return user

def require_admin(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    """Зависимость FastAPI: требует прав администратора."""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Недостаточно прав (требуется роль администратора)")
    return user
