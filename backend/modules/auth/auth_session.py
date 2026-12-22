from fastapi.responses import JSONResponse

from backend.modules.auth.auth_config import load_auth_config
from backend.modules.auth.auth_tokens import create_session_token
from backend.modules.auth.dependencies import SESSION_COOKIE_NAME

def build_auth_response(username: str, role: str, auth_type: str) -> JSONResponse:
    """Создаёт JSON-ответ с подписанной HTTP-only cookie сессии."""
    cfg = load_auth_config()
    ttl = int(cfg.get("session_ttl_seconds", 86400))
    token = create_session_token({
        "username": username,
        "role": role,
        "auth_type": auth_type,
    })

    response = JSONResponse(content={
        "status": "ok",
        "user": {"username": username, "role": role, "auth_type": auth_type},
    })
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=ttl,
        httponly=True,
        samesite="lax",
    )
    return response
