from typing import Any, Dict, List, Optional
from backend.core.db_init import get_db_connection

def get_local_user(username: str) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, role, is_active FROM users WHERE lower(username) = lower(?)",
            (username.strip(),),
        ).fetchone()
        return dict(row) if row else None

def count_local_users() -> int:
    with get_db_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
        return int(row["cnt"]) if row else 0

def create_local_user(username: str, password_hash: str, role: str = "user") -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username.strip(), password_hash, role),
        )
        conn.commit()
        return {"id": cursor.lastrowid, "username": username.strip(), "role": role}

def list_local_users() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT id, username, role, is_active, created_at FROM users ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]

def update_local_user(
    user_id: int,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    password_hash: Optional[str] = None,
) -> bool:
    fields = []
    params = []
    if role is not None:
        fields.append("role = ?")
        params.append(role)
    if is_active is not None:
        fields.append("is_active = ?")
        params.append(1 if is_active else 0)
    if password_hash is not None:
        fields.append("password_hash = ?")
        params.append(password_hash)

    if not fields:
        return False

    params.append(user_id)
    with get_db_connection() as conn:
        cur = conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", params)
        conn.commit()
        return cur.rowcount > 0

def delete_local_user(user_id: int) -> bool:
    with get_db_connection() as conn:
        cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0

def get_user_by_username(username: str) -> Optional[dict]:
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, role, is_active, created_at FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return dict(row) if row else None
