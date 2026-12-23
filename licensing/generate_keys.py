from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

LIC_DIR = Path(__file__).resolve().parent
PRIVATE_KEY_PATH = LIC_DIR / "private_key.pem"
PUBLIC_KEY_PATH = LIC_DIR / "public_key.pem"

def main() -> None:
    if PRIVATE_KEY_PATH.exists():
        print(f"[!] Приватный ключ уже существует: {PRIVATE_KEY_PATH}")
        print("    Удалите его вручную, если действительно хотите перевыпустить пару ключей.")
        return

    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    PRIVATE_KEY_PATH.write_bytes(priv_pem)
    PRIVATE_KEY_PATH.chmod(0o600)
    PUBLIC_KEY_PATH.write_bytes(pub_pem)
    (LIC_DIR / "issued").mkdir(parents=True, exist_ok=True)

    print(f"[OK] Приватный ключ сохранён (секретно!): {PRIVATE_KEY_PATH}")
    print(f"[OK] Публичный ключ сохранён (для проверки): {PUBLIC_KEY_PATH}")

if __name__ == "__main__":
    main()
