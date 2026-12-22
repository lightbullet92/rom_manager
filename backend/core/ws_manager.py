import asyncio
import json
from typing import Any, Dict, Set
from fastapi import WebSocket


class ConnectionManager:
    """Управляет активными WebSocket-соединениями и рассылкой событий в реальном времени."""

    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    @property
    def active_count(self) -> int:
        return len(self._connections)

    async def broadcast(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Отправляет JSON-событие всем подключённым клиентам, удаляя оборванные сокеты."""
        async with self._lock:
            targets = list(self._connections)

        if not targets:
            return

        message = json.dumps(
            {"type": event_type, "data": payload},
            ensure_ascii=False,
        )

        dead_sockets: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:
                dead_sockets.append(ws)

        if dead_sockets:
            async with self._lock:
                for ws in dead_sockets:
                    self._connections.discard(ws)

    async def broadcast_task(self, task_dict: Dict[str, Any]) -> None:
        """Уведомляет клиентов об обновлении прогресса или статуса фоновой задачи."""
        await self.broadcast("task_update", task_dict)

    async def broadcast_drives(self, drives_list: list[Dict[str, Any]]) -> None:
        """Уведомляет клиентов об изменении состояния оптических приводов."""
        await self.broadcast("drives_update", {"drives": drives_list})


ws_manager = ConnectionManager()
