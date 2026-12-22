import asyncio
from datetime import datetime
from typing import Awaitable, Callable

from backend.core.task_models import TaskItem
from backend.core.ws_manager import ws_manager

def broadcast_task_update(task: TaskItem) -> None:
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(ws_manager.broadcast_task(task.to_dict()))
    except RuntimeError:
        pass

async def execute_task_lifecycle(
    task: TaskItem,
    lock: asyncio.Lock,
    worker_coro: Callable[[TaskItem], Awaitable[None]],
) -> None:
    """Выполняет жизненный цикл фоновой задачи под блокировкой устройства."""
    try:
        async with lock:
            task.status = "running"
            task.message = "Выполнение..."
            broadcast_task_update(task)

            await worker_coro(task)

            if task.status != "cancelled":
                task.status = "completed"
                task.progress = 100.0
                if not task.message or task.message == "Выполнение...":
                    task.message = "Успешно завершено"
    except asyncio.CancelledError:
        task.status = "cancelled"
        task.message = "Задача отменена пользователем"
    except Exception as exc:
        task.status = "failed"
        task.error = str(exc)
        task.message = f"Ошибка: {exc}"
    finally:
        task.finished_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        broadcast_task_update(task)
