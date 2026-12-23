import base64
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import HTTPException

from backend.core.config import BASE_DIR, DATA_DIR

PUBLIC_KEY_PATH = BASE_DIR / "licensing" / "public_key.pem"
LICENSE_FILE_PATH = DATA_DIR / "license.lic"

ALL_PAID_FEATURES = ("ad_ldap", "network_br0", "smb_nfs", "branding")

def get_hardware_id() -> str:
    """Вычисляет стабильный аппаратный ID сервера на базе machine-id, product_uuid и MAC-адресов."""
    parts: List[str] = []

    for sys_path in (
        Path("/etc/machine-id"),
        Path("/sys/class/dmi/id/product_uuid"),
        Path("/sys/class/dmi/id/board_serial"),
    ):
        try:
            if sys_path.exists():
                val = sys_path.read_text(encoding="utf-8", errors="ignore").strip().lower()
                if val and val != "none":
                    parts.append(val)
        except OSError:
            continue

    net_dir = Path("/sys/class/net")
    if net_dir.exists():
        for iface in sorted(net_dir.iterdir(), key=lambda p: p.name):
            if iface.name.startswith(("lo", "docker", "veth", "virbr", "tun", "tap")):
                continue
            addr_file = iface / "address"
            try:
                if addr_file.exists():
                    mac = addr_file.read_text(encoding="utf-8").strip().lower()
                    if mac and mac != "00:00:00:00:00:00":
                        parts.append(f"{iface.name}:{mac}")
            except OSError:
                continue

    if not parts:
        parts.append(os.uname().nodename)

    raw_fingerprint = "|".join(parts).encode("utf-8")
    digest = hashlib.sha256(raw_fingerprint).hexdigest()[:24]
    return "-".join(digest[i:i + 6] for i in range(0, 24, 6))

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
            detail=f"Модуль '{feature_name}' недоступен в редакции Community. Загрузите файл лицензии в разделе Настройки.",
        )

