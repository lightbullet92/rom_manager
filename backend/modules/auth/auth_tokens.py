from typing import Any, Dict, Optional

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from passlib.context import CryptContext

from backend.modules.auth.auth_config import load_auth_config

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def _get_serializer() -> URLSafeTimedSerializer:
    cfg = load_auth_config()
    return URLSafeTimedSerializer(cfg["secret_key"], salt="rom-manager-session")

def create_session_token(payload: Dict[str, Any]) -> str:
    return _get_serializer().dumps(payload)

def decode_session_token(token: str) -> Optional[Dict[str, Any]]:
    cfg = load_auth_config()
    max_age = int(cfg.get("session_ttl_seconds", 86400))
    try:
        return _get_serializer().loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None
