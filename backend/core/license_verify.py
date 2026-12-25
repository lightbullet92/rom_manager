import base64
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from backend.core.config import BASE_DIR
from backend.core.license_hwid import get_hardware_id

PUBLIC_KEY_PATH = BASE_DIR / "licensing" / "public_key.pem"
ALL_PAID_FEATURES = ("ad_ldap", "network_br0", "smb_nfs", "branding", "archive_merge")

def _canonical_payload_bytes(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def verify_license_document(lic_doc: dict, current_hwid: Optional[str] = None) -> Dict[str, Any]:
    """Проверяет цифровую подпись Ed25519, Hardware ID и срок действия лицензии."""
    if not isinstance(lic_doc, dict) or "payload" not in lic_doc or "signature" not in lic_doc:
        raise ValueError("Некорректный формат файла лицензии (отсутствуют payload или signature)")

    payload = lic_doc["payload"]
    sig_b64 = lic_doc["signature"]
    if not isinstance(payload, dict) or not isinstance(sig_b64, str):
        raise ValueError("Повреждённая структура данных в файле лицензии")

    if not PUBLIC_KEY_PATH.exists():
        raise ValueError("На сервере отсутствует публичный ключ проверки (licensing/public_key.pem)")

    pub_key = serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())
    if not isinstance(pub_key, Ed25519PublicKey):
        raise ValueError("Неверный формат публичного ключа Ed25519")

    try:
        signature_bytes = base64.b64decode(sig_b64)
        pub_key.verify(signature_bytes, _canonical_payload_bytes(payload))
    except (InvalidSignature, Exception):
        raise ValueError("Недействительная цифровая подпись файла лицензии")

    hw_id = current_hwid or get_hardware_id()
    lic_hwid = str(payload.get("hw_id") or "").strip().lower()
    if lic_hwid != "any" and lic_hwid != hw_id.lower():
        raise ValueError(f"Лицензия выпущена для другого сервера (ожидается HWID: {lic_hwid})")

    expires_at = str(payload.get("expires_at") or "").strip().lower()
    if expires_at != "perpetual":
        try:
            exp_date = datetime.strptime(expires_at, "%Y-%m-%d").date()
            today_utc = datetime.now(timezone.utc).date()
            if today_utc > exp_date:
                raise ValueError(f"Срок действия лицензии истёк ({expires_at})")
        except ValueError as e:
            if "Срок действия" in str(e):
                raise
            raise ValueError(f"Некорректная дата окончания лицензии: {expires_at}")

    raw_features = payload.get("features") or []
    active_features = [f for f in raw_features if f in ALL_PAID_FEATURES]

    return {
        "is_licensed": True,
        "status": "active",
        "error": "",
        "hw_id": hw_id,
        "license_id": payload.get("license_id", ""),
        "customer_name": payload.get("customer_name", ""),
        "email": payload.get("email", ""),
        "organization": payload.get("organization", ""),
        "edition": payload.get("edition", "ENTERPRISE"),
        "issued_at": payload.get("issued_at", ""),
        "expires_at": payload.get("expires_at", ""),
        "features": active_features,
    }
