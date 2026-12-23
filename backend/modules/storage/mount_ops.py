import re

from backend.core.license_manager import has_feature
from backend.modules.storage.mount_os import is_path_mounted, run_mount, run_umount
from backend.modules.storage.mount_queries import build_mount_point
from backend.modules.storage.mount_store import (
    load_mounted_state,
    load_saved_mounts,
    save_mounted_state,
    save_mounts_config,
)

async def execute_mount_share(
    owner: str,
    name: str,
    protocol: str,
    source: str,
    username: str = "",
    password: str = "",
    domain: str = "",
    options: str = "",
    auto_mount: bool = True,
) -> tuple[bool, str]:
    clean_name = re.sub(r"[^\w\-]", "_", name.strip())
    if not clean_name:
        return False, "Некорректное имя папки"

    store_key = f"{owner}:{clean_name}"
    mp = build_mount_point(owner, clean_name)
    mp.mkdir(parents=True, exist_ok=True)

    if await is_path_mounted(mp):
        return False, f"Шара '{clean_name}' уже примонтирована"

    ok, err = await run_mount(mp, protocol, source, username, password, domain, options)
    if not ok:
        return False, err

    saved = load_saved_mounts()
    saved[store_key] = {
        "owner": owner,
        "name": clean_name,
        "protocol": protocol,
        "source": source,
        "username": username,
        "password": password,
        "domain": domain,
        "options": options,
        "auto_mount": auto_mount,
    }
    save_mounts_config(saved)

    state = load_mounted_state()
    state[store_key] = {
        "owner": owner,
        "name": clean_name,
        "protocol": protocol,
        "source": source,
        "mount_point": str(mp),
    }
    save_mounted_state(state)
    return True, ""

async def execute_remount_saved(owner: str, name: str) -> tuple[bool, str]:
    store_key = f"{owner}:{name}"
    saved = load_saved_mounts()
    cfg = saved.get(store_key)
    if not cfg:
        return False, "Конфигурация шары не найдена"
    return await execute_mount_share(
        owner=owner,
        name=name,
        protocol=cfg["protocol"],
        source=cfg["source"],
        username=cfg.get("username", ""),
        password=cfg.get("password", ""),
        domain=cfg.get("domain", ""),
        options=cfg.get("options", ""),
        auto_mount=cfg.get("auto_mount", True),
    )

async def execute_unmount_share(owner: str, name: str, remove_config: bool = False) -> tuple[bool, str]:
    store_key = f"{owner}:{name}"
    mp = build_mount_point(owner, name)
    if await is_path_mounted(mp):
        ok, err = await run_umount(mp)
        if not ok:
            return False, err

    state = load_mounted_state()
    state.pop(store_key, None)
    save_mounted_state(state)

    if remove_config:
        saved = load_saved_mounts()
        saved.pop(store_key, None)
        save_mounts_config(saved)
        if mp.exists() and not any(mp.iterdir()):
            mp.rmdir()

    return True, ""

async def execute_mount_all_auto() -> None:
    if not has_feature("smb_nfs"):
        return
    saved = load_saved_mounts()
    for cfg in saved.values():
        if cfg.get("auto_mount", True):
            await execute_remount_saved(cfg["owner"], cfg["name"])
