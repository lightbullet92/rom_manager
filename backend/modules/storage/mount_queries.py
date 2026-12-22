import re
from pathlib import Path
from typing import Any, Dict, List

from backend.core.config import MOUNTS_DIR
from backend.modules.storage.mount_os import is_path_mounted
from backend.modules.storage.mount_store import (
    load_mounted_state,
    load_saved_mounts,
    save_mounted_state,
)

def safe_user_dir(owner: str) -> str:
    clean = re.sub(r"[^\w.\-]", "_", owner.strip())
    return clean or "anonymous"

def build_mount_point(owner: str, name: str) -> Path:
    clean_name = re.sub(r"[^\w\-]", "_", name.strip())
    if not clean_name:
        raise ValueError("Некорректное имя точки монтирования")
    return (MOUNTS_DIR / safe_user_dir(owner) / clean_name).resolve()

async def query_user_mounts(username: str, is_admin: bool = False) -> List[Dict[str, Any]]:
    saved = load_saved_mounts()
    state = load_mounted_state()
    result: List[Dict[str, Any]] = []

    for store_key, cfg in saved.items():
        owner = cfg.get("owner", "admin")
        if not is_admin and owner != username:
            continue

        name = cfg.get("name", store_key.split(":")[-1])
        mp = build_mount_point(owner, name)
        mounted = await is_path_mounted(mp)

        if mounted and store_key not in state:
            state[store_key] = {
                "owner": owner,
                "name": name,
                "protocol": cfg["protocol"],
                "source": cfg["source"],
                "mount_point": str(mp),
            }
        elif not mounted and store_key in state:
            state.pop(store_key, None)

        result.append({
            "id": store_key,
            "owner": owner,
            "name": name,
            "protocol": cfg["protocol"],
            "source": cfg["source"],
            "mount_point": f"mounts/{safe_user_dir(owner)}/{name}",
            "auto_mount": cfg.get("auto_mount", True),
            "is_mounted": mounted,
        })

    save_mounted_state(state)
    return result
