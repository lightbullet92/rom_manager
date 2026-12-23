import json
from typing import Any, Dict

from backend.core.config import AUTH_CONFIG_PATH, load_auth_settings

def load_auth_config() -> Dict[str, Any]:
    """Возвращает текущую конфигурацию аутентификации и домена из auth.json."""
    return load_auth_settings()

def save_auth_config(new_cfg: Dict[str, Any]) -> None:
    """Сохраняет обновленную конфигурацию аутентификации и домена в auth.json."""
    current = load_auth_settings()
    current["allow_local_registration"] = bool(new_cfg.get("allow_local_registration", True))
    current["session_ttl_seconds"] = int(new_cfg.get("session_ttl_seconds", 86400))

    if "domain" in new_cfg and isinstance(new_cfg["domain"], dict):
        dom = current.setdefault("domain", {})
        dom["enabled"] = bool(new_cfg["domain"].get("enabled", False))
        dom["ldap_url"] = str(new_cfg["domain"].get("ldap_url", "")).strip()
        dom["domain_name"] = str(new_cfg["domain"].get("domain_name", "")).strip()
        dom["base_dn"] = str(new_cfg["domain"].get("base_dn", "")).strip()
        dom["admin_group"] = str(new_cfg["domain"].get("admin_group", "")).strip()
        dom["use_ssl"] = bool(new_cfg["domain"].get("use_ssl", False))

    AUTH_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(AUTH_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(current, f, ensure_ascii=False, indent=2)

get_auth_config = load_auth_config
