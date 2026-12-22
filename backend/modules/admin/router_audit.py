from fastapi import APIRouter, Query, Request

from backend.core.audit import record_audit
from backend.core.database import clear_audit_logs, get_audit_logs

router = APIRouter()

@router.get("/audit")
async def read_audit_logs(limit: int = Query(100, ge=1, le=500)):
    return {"logs": get_audit_logs(limit=limit)}

@router.delete("/audit")
async def wipe_audit_logs(request: Request):
    clear_audit_logs()
    record_audit(request, action="audit_clear", target="audit_logs")
    return {"status": "cleared"}
