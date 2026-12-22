from typing import Any, Dict, List
from backend.core.db_init import get_db_connection

def log_audit_event(
    username: str,
    action: str,
    target: str = "",
    details: str = "",
    auth_type: str = "local",
    ip_address: str = "",
) -> None:
    """Записывает событие в журнал аудита."""
    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (username, auth_type, action, target, details, ip_address)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (username, auth_type, action, target, details, ip_address),
        )
        conn.commit()

def get_audit_logs(limit: int = 100) -> List[Dict[str, Any]]:
    """Возвращает последние записи журнала аудита."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, username, auth_type, action, target, details, ip_address,
                   datetime(created_at, 'localtime') AS created_at
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

def clear_audit_logs() -> None:
    """Очищает журнал аудита."""
    with get_db_connection() as conn:
        conn.execute("DELETE FROM audit_logs")
        conn.commit()
