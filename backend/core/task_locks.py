import asyncio
from typing import Dict

class DeviceLockRegistry:
    """Управляет блокировками устройств и виртуальных воркеров (asyncio.Lock)."""

    def __init__(self) -> None:
        self._locks: Dict[str, asyncio.Lock] = {}

    def get_lock(self, device: str) -> asyncio.Lock:
        if device not in self._locks:
            self._locks[device] = asyncio.Lock()
        return self._locks[device]

    def is_busy(self, device: str) -> bool:
        lock = self._locks.get(device)
        return bool(lock and lock.locked())
