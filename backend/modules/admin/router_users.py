import re
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.database import (
    create_local_user,
    delete_local_user,
    get_local_user,
    list_local_users,
    update_local_user,
)
from backend.modules.admin.schemas import AdminCreateUserRequest, AdminUpdateUserRequest
from backend.modules.auth.security import hash_password

router = APIRouter()

@router.get("/users")
async def get_users():
    return {"users": list_local_users()}

@router.post("/users")
async def admin_create_user(payload: AdminCreateUserRequest, request: Request):
    username = payload.username.strip()
    if not re.match(r"^[a-zA-Z0-9_.\-]{3,32}$", username):
        raise HTTPException(status_code=400, detail="Некорректный формат логина")
    if get_local_user(username):
        raise HTTPException(status_code=409, detail="Пользователь с таким логином уже существует")

    created = create_local_user(username, hash_password(payload.password), role=payload.role)
    record_audit(request, action="admin_user_create", target=username, details=f"Role: {payload.role}")
    return {"status": "created", "user": created}

@router.patch("/users/{user_id}")
async def admin_update_user(
    user_id: int,
    payload: AdminUpdateUserRequest,
    request: Request,
):
    current_admin = getattr(request.state, "user", None) or {}
    users = list_local_users()
    target = next((u for u in users if u["id"] == user_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if target["username"].lower() == current_admin.get("username", "").lower():
        if payload.role == "user" or payload.is_active is False:
            raise HTTPException(
                status_code=400,
                detail="Нельзя снять права администратора или заблокировать самого себя",
            )

    # Защита от блокировки или понижения последнего активного администратора
    if target["role"] == "admin" and target["is_active"]:
        if payload.role == "user" or payload.is_active is False:
            active_admins = [u for u in users if u["role"] == "admin" and u["is_active"]]
            if len(active_admins) <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="В системе должен оставаться хотя бы один активный администратор",
                )

    pwd_hash = hash_password(payload.new_password) if payload.new_password else None
    updated = update_local_user(
        user_id=user_id,
        role=payload.role,
        is_active=payload.is_active,
        password_hash=pwd_hash,
    )
    if not updated:
        raise HTTPException(status_code=400, detail="Нет данных для обновления")

    record_audit(request, action="admin_user_update", target=target["username"])
    return {"status": "updated"}

@router.delete("/users/{user_id}")
async def admin_remove_user(
    user_id: int,
    request: Request,
):
    current_admin = getattr(request.state, "user", None) or {}
    users = list_local_users()
    target = next((u for u in users if u["id"] == user_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if target["username"].lower() == current_admin.get("username", "").lower():
        raise HTTPException(status_code=400, detail="Нельзя удалить собственную учетную запись")

    if target["role"] == "admin" and target["is_active"]:
        active_admins = [u for u in users if u["role"] == "admin" and u["is_active"]]
        if len(active_admins) <= 1:
            raise HTTPException(
                status_code=400,
                detail="Нельзя удалить последнего активного администратора",
            )

    delete_local_user(user_id)
    record_audit(request, action="admin_user_delete", target=target["username"])
    return {"status": "deleted"}
