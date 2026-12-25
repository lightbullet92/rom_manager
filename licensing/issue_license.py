import argparse
import base64
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

LIC_DIR = Path(__file__).resolve().parent
PRIVATE_KEY_PATH = LIC_DIR / "private_key.pem"
ISSUED_DIR = LIC_DIR / "issued"

AVAILABLE_FEATURES = ("ad_ldap", "network_br0", "smb_nfs", "branding", "archive_merge")

def canonical_payload_bytes(payload: dict) -> bytes:
    """Детерминированная сериализация JSON для проверки и создания цифровой подписи."""
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def issue_license(
    customer_name: str,
    email: str,
    organization: str,
    hw_id: str,
    features: list[str],
    days: int,
    edition: str = "ENTERPRISE",
) -> Path:
    if not PRIVATE_KEY_PATH.exists():
        raise FileNotFoundError(f"Не найден приватный ключ {PRIVATE_KEY_PATH}. Сначала запустите generate_keys.py")

    raw_priv = PRIVATE_KEY_PATH.read_bytes()
    private_key = serialization.load_pem_private_key(raw_priv, password=None)
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("Ожидался приватный ключ формата Ed25519")

    now_utc = datetime.now(timezone.utc)
    expires_at = (now_utc + timedelta(days=days)).strftime("%Y-%m-%d") if days > 0 else "perpetual"
    lic_id = f"LIC-{now_utc.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    payload = {
        "license_id": lic_id,
        "customer_name": customer_name.strip(),
        "email": email.strip(),
        "organization": organization.strip(),
        "hw_id": hw_id.strip().lower(),
        "edition": edition.strip().upper(),
        "features": sorted(set(features)),
        "issued_at": now_utc.strftime("%Y-%m-%d"),
        "expires_at": expires_at,
    }

    signature = private_key.sign(canonical_payload_bytes(payload))
    lic_document = {
        "payload": payload,
        "signature": base64.b64encode(signature).decode("ascii"),
    }

    ISSUED_DIR.mkdir(parents=True, exist_ok=True)
    safe_org = "".join(c if c.isalnum() else "_" for c in organization.strip())[:24].strip("_") or "client"
    out_file = ISSUED_DIR / f"{lic_id}_{safe_org}.lic"
    out_file.write_text(json.dumps(lic_document, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_file

def main() -> None:
    parser = argparse.ArgumentParser(description="Генератор файлов лицензии ROM Manager (.lic)")
    parser.add_argument("--name", required=True, help="ФИО контактного лица")
    parser.add_argument("--email", required=True, help="Email заказчика")
    parser.add_argument("--org", required=True, help="Название организации")
    parser.add_argument("--hwid", required=True, help="Hardware ID сервера заказчика (или 'ANY' для тестовой)")
    parser.add_argument(
        "--features",
        default="all",
        help=f"Модули через запятую ({','.join(AVAILABLE_FEATURES)}) или 'all'",
    )
    parser.add_argument("--days", type=int, default=365, help="Срок действия в днях (0 = бессрочная)")
    parser.add_argument("--edition", default="ENTERPRISE", help="Название редакции (PRO / ENTERPRISE)")
    args = parser.parse_args()

    if args.features.strip().lower() == "all":
        selected_features = list(AVAILABLE_FEATURES)
    else:
        selected_features = [f.strip() for f in args.features.split(",") if f.strip() in AVAILABLE_FEATURES]

    out_path = issue_license(
        customer_name=args.name,
        email=args.email,
        organization=args.org,
        hw_id=args.hwid,
        features=selected_features,
        days=args.days,
        edition=args.edition,
    )
    print(f"[OK] Лицензия успешно выпущена: {out_path}")

if __name__ == "__main__":
    main()
