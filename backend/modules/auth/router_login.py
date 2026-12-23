from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from backend.core.audit import record_audit
from backend.core.database import get_local_user
from backend.core.license_manager import require_feature
from backend.modules.auth.auth_ldap import authenticate_domain_user
from backend.modules.auth.auth_session import build_auth_response
from backend.modules.auth.auth_tokens import verify_password
from backend.modules.auth.dependencies import SESSION_COOKIE_NAME
from backend.modules.auth.schemas import LoginRequest

router = APIRouter()

@router.post("/login")
async def login(payload: LoginRequest, request: Request):
    username = payload.username.strip()
    if not username or not payload.password:
        raise HTTPException(status_code=400, detail="Введите логин и пароль")

    if payload.auth_type == "domain":
        require_feature("ad_ldap")
        ok, domain_role, err = await authenticate_domain_user(username, payload.password)
        if not ok:
            record_audit(
                request,
                action="login_failed",
                target=username,
                details=f"Domain: {err}",
                username_override=username,
                auth_type_override="domain",
            )
            raise HTTPException(status_code=401, detail=err or "Неверные доменные учетные данные")

        record_audit(
            request,
            action="login_success",
            target=username,
            details=f"Domain auth (Role: {domain_role})",
            username_override=username,
            auth_type_override="domain",
        )
        return build_auth_response(username=username, role=domain_role, auth_type="domain")

    user = get_local_user(username)
    if not user or not verify_password(payload.password, user["password_hash"]):
        record_audit(
            request,
            action="login_failed",
            target=username,
            details="Invalid local credentials",
            username_override=username,
            auth_type_override="local",
        )
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")

    if not user["is_active"]:
        record_audit(
            request,
            action="login_blocked",
            target=username,
            username_override=username,
            auth_type_override="local",
        )
        raise HTTPException(status_code=403, detail="Учетная запись заблокирована администратором")

    record_audit(
        request,
        action="login_success",
        target=user["username"],
        details=f"Role: {user['role']}",
        username_override=user["username"],
        auth_type_override="local",
    )
    return build_auth_response(username=user["username"], role=user["role"], auth_type="local")

@router.post("/logout")
async def logout(request: Request):
    record_audit(request, action="logout")
    response = JSONResponse(content={"status": "logged_out"})
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response
