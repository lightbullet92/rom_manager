import json
from typing import Any, Dict
from fastapi import HTTPException

from backend.core.config import DATA_DIR
from backend.core.license_hwid import get_hardware_id
from backend.core.license_verify import ALL_PAID_FEATURES, verify_license_document

LICENSE_FILE_PATH = DATA_DIR / "license.lic"

def get_license_status() -> Dict[str, Any]:
    """Возвращает актуальный статус лицензии на сервере (Community или Enterprise)."""
    hw_id = get_hardware_id()
    base_state: Dict[str, Any] = {
        "is_licensed": False,
        "status": "community",
        "error": "",
        "hw_id": hw_id,
        "license_id": "",
        "customer_name": "",
        "email": "",
        "organization": "",
        "edition": "COMMUNITY",
        "issued_at": "",
        "expires_at": "",
        "features": [],
    }

    if not LICENSE_FILE_PATH.exists():
        return base_state

    try:
        raw_text = LICENSE_FILE_PATH.read_text(encoding="utf-8")
        lic_doc = json.loads(raw_text)
        return verify_license_document(lic_doc, current_hwid=hw_id)
    except Exception as exc:
        base_state["status"] = "invalid"
        base_state["error"] = str(exc)
        return base_state

def has_feature(feature_name: str) -> bool:
    """Проверяет, активирован ли указанный платный модуль в текущей лицензии."""
    if feature_name not in ALL_PAID_FEATURES:
        return True
    state = get_license_status()
    return state["is_licensed"] and (feature_name in state["features"])

def require_feature(feature_name: str) -> None:
    """FastAPI-проверка: выбрасывает HTTP 403, если модуль не разблокирован лицензией."""
    if not has_feature(feature_name):
        raise HTTPException(
            status_code=403,
            detail=f"Модуль '{feature_name}' недоступен в редакции Community. Загрузите файл лицензии в разделе Система и лицензия.",
        )
