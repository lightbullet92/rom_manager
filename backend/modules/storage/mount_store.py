import json
from typing import Any, Dict

from backend.core.config import MOUNTED_STATE_PATH, MOUNTS_CONFIG_PATH


def load_saved_mounts() -> Dict[str, Dict[str, Any]]:
    if not MOUNTS_CONFIG_PATH.exists():
        return {}
    try:
        data = json.loads(MOUNTS_CONFIG_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}
        # Миграция старых записей без ключа владельца
        normalized: Dict[str, Dict[str, Any]] = {}
        for key, cfg in data.items():
            if not isinstance(cfg, dict):
                continue
            owner = str(cfg.get("owner") or "admin").strip()
            name = str(cfg.get("name") or key.split(":")[-1]).strip()
            store_key = f"{owner}:{name}"
            cfg["owner"] = owner
            cfg["name"] = name
            normalized[store_key] = cfg
        return normalized
    except (json.JSONDecodeError, OSError):
        return {}


def save_mounts_config(mounts: Dict[str, Dict[str, Any]]) -> None:
    MOUNTS_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MOUNTS_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(mounts, f, ensure_ascii=False, indent=2)


def load_mounted_state() -> Dict[str, Dict[str, Any]]:
    if not MOUNTED_STATE_PATH.exists():
        return {}
    try:
        data = json.loads(MOUNTED_STATE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_mounted_state(state: Dict[str, Dict[str, Any]]) -> None:
    MOUNTED_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MOUNTED_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
