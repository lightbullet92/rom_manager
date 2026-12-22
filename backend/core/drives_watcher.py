import asyncio
import json
from typing import Any, Dict, List

from backend.core.drive_manager import DriveManager
from backend.core.task_queue import task_manager
from backend.core.ws_manager import ws_manager

class DrivesWatcher:
    """Фоновый мониторинг оптических приводов с рассылкой изменений по WebSocket."""

    def __init__(self, poll_interval: float = 2.5) -> None:
        self.poll_interval = poll_interval
        self.manager = DriveManager()
        self._last_snapshot: str = ""
        self._task: asyncio.Task | None = None

    async def _collect_state(self) -> List[Dict[str, Any]]:
        drives = await self.manager.get_drives()
        for d in drives:
            d["is_busy"] = task_manager.is_device_busy(d["path"])
        return drives

    async def _loop(self) -> None:
        while True:
            try:
                # Опрашиваем железо только если есть подключённые браузеры
                if ws_manager.active_count > 0:
                    drives = await self._collect_state()
                    snapshot = json.dumps(drives, sort_keys=True, ensure_ascii=False)
                    if snapshot != self._last_snapshot:
                        self._last_snapshot = snapshot
                        await ws_manager.broadcast_drives(drives)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

            await asyncio.sleep(self.poll_interval)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

drives_watcher = DrivesWatcher()
