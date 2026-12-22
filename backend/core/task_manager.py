import asyncio
import uuid
from datetime import datetime
from typing import Awaitable, Callable, Dict, List

from backend.core.task_locks import DeviceLockRegistry
from backend.core.task_models import TaskItem
from backend.core.task_runner import broadcast_task_update, execute_task_lifecycle

class TaskManager:
    def __init__(self) -> None:
        self._tasks: Dict[str, TaskItem] = {}
        self._handles: Dict[str, asyncio.Task] = {}
        self._locks = DeviceLockRegistry()

    def is_device_busy(self, device: str) -> bool:
        return self._locks.is_busy(device)

    def get_all_tasks(self) -> List[dict]:
        items = list(self._tasks.values())
        items.reverse()
        return [t.to_dict() for t in items]

    def list_tasks(self) -> List[dict]:
        return self.get_all_tasks()

    def update_progress(self, task_id: str, progress: float, message: str = "") -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task.progress = round(min(max(progress, 0.0), 100.0), 1)
        if message:
            task.message = message
        broadcast_task_update(task)

    async def submit_task(
        self,
        device: str,
        task_type: str,
        description: str,
        worker_coro: Callable[[TaskItem], Awaitable[None]],
    ) -> TaskItem:
        if self.is_device_busy(device):
            raise RuntimeError(f"Устройство или ресурс '{device}' уже занят выполнением другой задачи")

        task_id = uuid.uuid4().hex[:12]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        task = TaskItem(
            id=task_id,
            device=device,
            task_type=task_type,
            description=description,
            created_at=now_str,
        )
        self._tasks[task_id] = task
        broadcast_task_update(task)

        lock = self._locks.get_lock(device)
        handle = asyncio.create_task(execute_task_lifecycle(task, lock, worker_coro))
        self._handles[task_id] = handle
        return task

    def cancel_task(self, task_id: str) -> bool:
        handle = self._handles.get(task_id)
        task = self._tasks.get(task_id)
        if not handle or not task or task.status not in ("pending", "running"):
            return False
        handle.cancel()
        return True

    def clear_finished(self) -> int:
        to_delete = [
            tid for tid, t in self._tasks.items()
            if t.status in ("completed", "failed", "cancelled")
        ]
        for tid in to_delete:
            self._tasks.pop(tid, None)
            self._handles.pop(tid, None)
        return len(to_delete)

TaskQueueManager = TaskManager
task_manager = TaskManager()
