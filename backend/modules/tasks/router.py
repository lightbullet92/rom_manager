from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.task_queue import task_manager

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])

@router.get("")
async def get_tasks():
    return {"tasks": task_manager.list_tasks()}

@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, request: Request):
    ok = await task_manager.cancel_task(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Активная задача не найдена или уже завершена")
    record_audit(request, action="task_cancel", target=task_id)
    return {"status": "cancelling", "id": task_id}

@router.delete("/history")
@router.delete("")
async def clear_tasks_history(request: Request):
    removed = task_manager.clear_finished()
    if removed > 0:
        record_audit(request, action="tasks_clear_history", details=f"Removed: {removed}")
    return {"status": "cleared", "removed": removed}
