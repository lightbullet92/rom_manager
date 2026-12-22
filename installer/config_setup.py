import json
from pathlib import Path
from typing import Any, Dict

from backend.core.config import (
    BASE_DIR,
    DB_CONFIG_PATH,
    DEFAULT_DB_PATH,
    MAIN_SETTINGS_PATH,
    PROXY_CONFIG_PATH,
    ensure_project_dirs,
    load_auth_settings,
)


def init_json_configs() -> Dict[str, Any]:
    """Создаёт базовые JSON-конфиги (settings, proxy, db, auth) при их отсутствии."""
    ensure_project_dirs()

    if not MAIN_SETTINGS_PATH.exists():
        default_settings: Dict[str, Any] = {
            "app_name": "ROM Manager",
            "domain": "deb-rom",
            "port": 80,
            "internal_port": 2999,
            "service_user": "rom_man",
            "project_path": str(BASE_DIR),
        }
        MAIN_SETTINGS_PATH.write_text(
            json.dumps(default_settings, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"  [OK] Создан {MAIN_SETTINGS_PATH.relative_to(BASE_DIR)}")
    else:
        default_settings = json.loads(MAIN_SETTINGS_PATH.read_text(encoding="utf-8"))
        print(f"  [OK] Загружен {MAIN_SETTINGS_PATH.relative_to(BASE_DIR)}")

    if not PROXY_CONFIG_PATH.exists():
        PROXY_CONFIG_PATH.write_text("{}\n", encoding="utf-8")
        print(f"  [OK] Создан {PROXY_CONFIG_PATH.relative_to(BASE_DIR)}")

    if not DB_CONFIG_PATH.exists():
        db_cfg = {"path": str(DEFAULT_DB_PATH.relative_to(BASE_DIR))}
        DB_CONFIG_PATH.write_text(
            json.dumps(db_cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"  [OK] Создан {DB_CONFIG_PATH.relative_to(BASE_DIR)}")

    load_auth_settings()
    print("  [OK] Проверен backend/settings/auth.json")

    return default_settings


def build_proxy_env_line() -> str:
    """Формирует строку Environment=... для systemd, если в proxy.json включён прокси."""
    if not PROXY_CONFIG_PATH.exists():
        return ""
    try:
        proxy = json.loads(PROXY_CONFIG_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return ""

    if not isinstance(proxy, dict) or not proxy.get("enabled"):
        return ""

    proto = proxy.get("protocol", "http")
    host = proxy.get("host", "")
    port = proxy.get("port", "")
    if not host or not port:
        return ""

    auth_part = ""
    if proxy.get("username"):
        user = proxy["username"]
        pwd = proxy.get("password", "")
        auth_part = f"{user}:{pwd}@"

    proxy_url = f"{proto}://{auth_part}{host}:{port}"
    noproxy = ",".join(proxy.get("noproxy", ["localhost", "127.0.0.1"]))
    return (
        f'Environment="HTTP_PROXY={proxy_url}" '
        f'"HTTPS_PROXY={proxy_url}" '
        f'"NO_PROXY={noproxy}"'
    )
