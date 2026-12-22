from typing import Optional
from fastapi import Request

from backend.core.database import log_audit_event

def record_audit(
    request: Request,
    action: str,
    target: str = "",
    details: str = "",
    username_override: Optional[str] = None,
    auth_type_override: Optional[str] = None,
) -> None:
    """Извлекает пользователя и IP из запроса (или использует переданные переопределения) и пишет запись в аудит."""
    user = getattr(request.state, "user", None) or {}
    username = username_override or user.get("username") or "anonymous"
    auth_type = auth_type_override or user.get("auth_type") or "local"

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip_address = forwarded.split(",")[0].strip()
    else:
        ip_address = request.client.host if request.client else ""

    log_audit_event(
        username=username,
        action=action,
        target=target,
        details=details,
        auth_type=auth_type,
        ip_address=ip_address,
    )
