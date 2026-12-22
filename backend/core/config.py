import json
import secrets
from pathlib import Path
from typing import Any, Dict

BASE_DIR = Path(__file__).resolve().parent.parent.parent

BACKEND_DIR = BASE_DIR / "backend"
SETTINGS_DIR = BACKEND_DIR / "settings"
FRONTEND_DIR = BASE_DIR / "frontend"
LOCALES_DIR = FRONTEND_DIR / "locales"

DATA_DIR = BASE_DIR / "data"
DB_DIR = DATA_DIR / "db"
FILES_DIR = DATA_DIR / "files"
MOUNTS_DIR = DATA_DIR / "mounts"
IMG_DIR = DATA_DIR / "img"
TEMP_BUILD_DIR = DATA_DIR / "tmp_iso_build"

MAIN_SETTINGS_PATH = SETTINGS_DIR / "settings.json"
AUTH_CONFIG_PATH = SETTINGS_DIR / "auth.json"
MOUNTS_CONFIG_PATH = SETTINGS_DIR / "mounts.json"
MOUNTED_STATE_PATH = DATA_DIR / "mounted_shares.json"
PROXY_CONFIG_PATH = SETTINGS_DIR / "proxy" / "proxy.json"
DB_CONFIG_PATH = SETTINGS_DIR / "db" / "database.json"
DEFAULT_DB_PATH = DB_DIR / "rom_manager.db"

def ensure_project_dirs() -> None:
    """Создаёт все рабочие директории проекта при их отсутствии."""
    for folder in (
        SETTINGS_DIR / "db",
        SETTINGS_DIR / "nginx",
        SETTINGS_DIR / "proxy",
        SETTINGS_DIR / "systemd",
        DB_DIR,
        FILES_DIR,
        MOUNTS_DIR,
        IMG_DIR,
        TEMP_BUILD_DIR,
        LOCALES_DIR / "ru",
        LOCALES_DIR / "en",
    ):
        folder.mkdir(parents=True, exist_ok=True)

def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}

def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def load_main_settings() -> Dict[str, Any]:
    """Загружает основные настройки из backend/settings/settings.json."""
    defaults: Dict[str, Any] = {
        "app_name": "ROM Manager",
        "domain": "deb-rom",
        "port": 80,
        "internal_port": 2999,
        "service_user": "rom_man",
        "project_path": str(BASE_DIR),
    }
    defaults.update(_read_json(MAIN_SETTINGS_PATH))
    return defaults

def load_auth_settings() -> Dict[str, Any]:
    """Загружает настройки аутентификации и AD/LDAP из backend/settings/auth.json."""
    if not AUTH_CONFIG_PATH.exists():
        default_auth: Dict[str, Any] = {
            "secret_key": secrets.token_hex(32),
            "session_ttl_seconds": 86400,
            "allow_local_registration": True,
            "domain": {
                "enabled": False,
                "ldap_url": "ldap://dc01.corp.local:389",
                "domain_name": "corp.local",
                "base_dn": "DC=corp,DC=local",
                "admin_group": "",
                "use_ssl": False,
            },
        }
        _write_json(AUTH_CONFIG_PATH, default_auth)
        return default_auth

    return _read_json(AUTH_CONFIG_PATH)

def load_proxy_settings() -> Dict[str, Any]:
    """Загружает настройки прокси из backend/settings/proxy/proxy.json."""
    return _read_json(PROXY_CONFIG_PATH)

def get_database_path() -> Path:
    """Возвращает путь к файлу SQLite из database.json или путь по умолчанию."""
    db_cfg = _read_json(DB_CONFIG_PATH)
    raw_path = db_cfg.get("path") or db_cfg.get("database")
    if raw_path:
        candidate = Path(raw_path)
        return candidate if candidate.is_absolute() else (BASE_DIR / candidate).resolve()
    return DEFAULT_DB_PATH
