import inspect
from fastapi import APIRouter, Depends, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.license_manager import require_feature
from backend.modules.admin.schemas import AuthSettingsUpdateRequest, LdapTestRequest
from backend.modules.auth.auth_config import get_auth_config, save_auth_config
from backend.modules.auth.auth_ldap import test_ldap_connection
from backend.modules.auth.dependencies import require_admin

router = APIRouter(dependencies=[Depends(require_admin)])

@router.get("/settings")
async def read_admin_settings():
    cfg = get_auth_config()
    safe_cfg = dict(cfg)
    safe_cfg.pop("secret_key", None)
    return safe_cfg

@router.post("/settings")
async def update_admin_settings(payload: AuthSettingsUpdateRequest, request: Request):
    if payload.domain_enabled:
        require_feature("ad_ldap")

    cfg = get_auth_config()
    cfg["allow_local_registration"] = payload.allow_local_registration
    cfg["session_ttl_hours"] = payload.session_ttl_hours
    cfg["domain"] = {
        "enabled": payload.domain_enabled,
        "ldap_url": payload.ldap_url.strip(),
        "domain_name": payload.domain_name.strip(),
        "base_dn": payload.base_dn.strip(),
        "admin_group": payload.admin_group.strip(),
        "use_ssl": payload.use_ssl,
    }
    save_auth_config(cfg)
    record_audit(
        request,
        action="settings_update",
        target="auth.json",
        details=f"AD enabled: {payload.domain_enabled}, TTL: {payload.session_ttl_hours}h",
    )
    return {"status": "saved"}

@router.post("/settings/test-ldap")
async def admin_test_ldap(payload: LdapTestRequest):
    require_feature("ad_ldap")
    try:
        res = test_ldap_connection({
            "ldap_url": payload.ldap_url.strip(),
            "use_ssl": payload.use_ssl,
        })
        if inspect.isawaitable(res):
            res = await res

        if isinstance(res, dict):
            ok = bool(res.get("ok") or res.get("status") == "ok")
            msg = str(res.get("message") or res.get("detail") or "")
        elif isinstance(res, tuple):
            ok = bool(res[0])
            msg = str(res[1]) if len(res) > 1 else ""
        else:
            ok = bool(res)
            msg = "OK" if ok else "Ошибка подключения к LDAP"
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Ошибка LDAP: {exc}")

    if not ok:
        raise HTTPException(status_code=400, detail=msg or "Не удалось подключиться к контроллеру домена")
    return {"status": "ok", "message": msg or "Подключение к контроллеру домена успешно установлено"}
