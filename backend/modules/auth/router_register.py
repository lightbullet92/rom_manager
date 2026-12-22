import re
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.database import count_local_users, create_local_user, get_local_user
from backend.modules.auth.auth_config import load_auth_config
from backend.modules.auth.auth_session import build_auth_response
from backend.modules.auth.auth_tokens import hash_password
from backend.modules.auth.schemas import RegisterRequest

router = APIRouter()

@router.post("/register")
async def register(payload: RegisterRequest, request: Request):
    cfg = load_auth_config()
    if not cfg.get("allow_local_registration", True):
        raise HTTPException(status_code=403, detail="Самостоятельная регистрация отключена администратором")

    username = payload.username.strip()
    if not re.match(r"^[a-zA-Z0-9_.\-]{3,32}$", username):
        raise HTTPException(
            status_code=400,
            detail="Логин должен содержать 3–32 символа (латиница, цифры, точка, дефис или _)",
        )

    if get_local_user(username):
        raise HTTPException(status_code=409, detail="Пользователь с таким логином уже существует")

    role = "admin" if count_local_users() == 0 else "user"
    created = create_local_user(username, hash_password(payload.password), role=role)

    record_audit(
        request,
        action="user_register",
        target=created["username"],
        details=f"Role: {role}",
        username_override=created["username"],
        auth_type_override="local",
    )
    return build_auth_response(username=created["username"], role=created["role"], auth_type="local")
