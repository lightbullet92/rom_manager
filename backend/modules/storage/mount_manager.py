from pathlib import Path
from typing import Any, Dict, List

from backend.modules.storage.mount_ops import (
    execute_mount_all_auto,
    execute_mount_share,
    execute_remount_saved,
    execute_unmount_share,
)
from backend.modules.storage.mount_os import is_path_mounted
from backend.modules.storage.mount_queries import build_mount_point, query_user_mounts

class MountManager:
    def get_mount_point(self, owner: str, name: str) -> Path:
        return build_mount_point(owner, name)

    async def is_mounted(self, mount_point: Path) -> bool:
        return await is_path_mounted(mount_point)

    async def list_mounts(self, username: str, is_admin: bool = False) -> List[Dict[str, Any]]:
        return await query_user_mounts(username, is_admin)

    async def mount_share(
        self,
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
        return await execute_mount_share(
            owner=owner,
            name=name,
            protocol=protocol,
            source=source,
            username=username,
            password=password,
            domain=domain,
            options=options,
            auto_mount=auto_mount,
        )

    async def remount_saved(self, owner: str, name: str) -> tuple[bool, str]:
        return await execute_remount_saved(owner, name)

    async def unmount_share(self, owner: str, name: str, remove_config: bool = False) -> tuple[bool, str]:
        return await execute_unmount_share(owner, name, remove_config)

    async def mount_all_auto(self) -> None:
        await execute_mount_all_auto()
