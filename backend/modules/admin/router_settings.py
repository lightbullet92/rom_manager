from fastapi import APIRouter, Request

from backend.core.audit import record_audit
from backend.modules.admin.schemas import AuthSettingsUpdateRequest, LdapTestRequest
from backend.modules.auth.security import (
    load_auth_config,
    save_auth_config,
    test_ldap_connection,
)

router = APIRouter()

@router.get("/settings")
async def get_admin_settings():
    cfg = load_auth_config()
    return {
        "allow_local_registration": cfg.get("allow_local_registration", True),
        "session_ttl_seconds": cfg.get("session_ttl_seconds", 86400),
        "domain": cfg.get("domain", {}),
    }

@router.put("/settings")
async def update_admin_settings(payload: AuthSettingsUpdateRequest, request: Request):
    save_auth_config(payload.model_dump())
    record_audit(
        request,
        action="settings_update",
        target="auth.json",
        details=f"Reg: {payload.allow_local_registration}, Domain: {payload.domain.enabled}",
    )
    return {"status": "saved"}

@router.post("/test-ldap")
async def check_ldap(payload: LdapTestRequest):
    ok, msg = await test_ldap_connection(payload.model_dump())
    return {"ok": ok, "message": msg}
