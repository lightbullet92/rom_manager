#!/usr/bin/env bash
set -euo pipefail

OPEN_MODE=false
for arg in "$@"; do
    case "$arg" in
        --open)
            OPEN_MODE=true
            ;;
        -h|--help)
            echo "Использование: $0 [--open]"
            echo "  Без флагов : собирает коммерческий пакет (оставляет только public_key.pem, вырезает генератор ключей)."
            echo "  --open     : собирает открытый пакет (полностью снимает ограничения платных модулей)."
            exit 0
            ;;
    esac
done

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(cat "${PROJECT_DIR}/VERSION" 2>/dev/null | tr -d '[:space:]' || echo "1.0.0")"
OUT_DIR="${PROJECT_DIR}/licensing/releases"
STAGE_DIR="$(mktemp -d /tmp/rom_manager_export.XXXXXX)"

if [ "$OPEN_MODE" = true ]; then
    PKG_NAME="rom_manager-v${VERSION}-open"
else
    PKG_NAME="rom_manager-v${VERSION}-appliance"
fi
TARGET_DIR="${STAGE_DIR}/${PKG_NAME}"

cleanup() {
    rm -rf "${STAGE_DIR}"
}
trap cleanup EXIT

echo "=== Сборка пакета: ${PKG_NAME} ==="
mkdir -p "${TARGET_DIR}" "${OUT_DIR}"

# 1. Копируем проект через tar без секретов, локальных БД и артефактов
tar -C "${PROJECT_DIR}" -cf - \
    --exclude='.git' \
    --exclude='.venv' \
    --exclude='venv' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='*.log' \
    --exclude='*.bak' \
    --exclude='backend/settings/*.json' \
    --exclude='data/db/*' \
    --exclude='data/files/*' \
    --exclude='data/mounts/*' \
    --exclude='data/tmp_iso_build/*' \
    --exclude='data/mounted_shares.json' \
    --exclude='data/license.lic' \
    --exclude='data/img/Logo.default.png' \
    --exclude='licensing/private_key.pem' \
    --exclude='licensing/generate_keys.py' \
    --exclude='licensing/issue_license.py' \
    --exclude='licensing/export_appliance.sh' \
    --exclude='licensing/issued' \
    --exclude='licensing/releases' \
    . | tar -C "${TARGET_DIR}" -xf -

# 2. Восстанавливаем .gitkeep в рабочих директориях
mkdir -p "${TARGET_DIR}/backend/settings" \
         "${TARGET_DIR}/data/db" \
         "${TARGET_DIR}/data/files" \
         "${TARGET_DIR}/data/mounts" \
         "${TARGET_DIR}/data/tmp_iso_build"
touch "${TARGET_DIR}/backend/settings/.gitkeep" \
      "${TARGET_DIR}/data/db/.gitkeep" \
      "${TARGET_DIR}/data/files/.gitkeep" \
      "${TARGET_DIR}/data/mounts/.gitkeep" \
      "${TARGET_DIR}/data/tmp_iso_build/.gitkeep"

# 3. Если передан флаг --open — разблокируем все модули в license_manager.py
if [ "$OPEN_MODE" = true ]; then
    echo "-> Активация режима --open (разблокировка всех модулей без .lic)..."
    rm -rf "${TARGET_DIR}/licensing"
    cat << 'EOF' > "${TARGET_DIR}/backend/core/license_manager.py"
from typing import Any, Dict

ALL_PAID_FEATURES = ("ad_ldap", "network_br0", "smb_nfs", "branding", "archive_merge")

def get_hardware_id() -> str:
    return "OPEN-EDITION"

def get_license_status() -> Dict[str, Any]:
    return {
        "is_licensed": True,
        "status": "active",
        "error": "",
        "hw_id": "OPEN-EDITION",
        "license_id": "OPEN-SOURCE",
        "customer_name": "Open Edition",
        "email": "",
        "organization": "Community / Open",
        "edition": "OPEN",
        "issued_at": "perpetual",
        "expires_at": "perpetual",
        "features": list(ALL_PAID_FEATURES),
    }

def has_feature(feature_name: str) -> bool:
    return True

def require_feature(feature_name: str) -> None:
    return None
EOF
fi

# 4. Актуализируем словари архитектуры для экспортируемого пакета
"${PROJECT_DIR}/.venv/bin/python" - << PY
import json
from pathlib import Path

root = Path("${TARGET_DIR}")
open_mode = "${OPEN_MODE}" == "true"

removed_keys = {
    "licensing/generate_keys.py",
    "licensing/issue_license.py",
    "licensing/export_appliance.sh",
}
if open_mode:
    removed_keys.update({"licensing", "licensing/public_key.pem"})

for lang in ("ru", "en"):
    dict_path = root / "installer" / "arch_dicts" / lang / "root.json"
    if dict_path.exists():
        data = json.loads(dict_path.read_text(encoding="utf-8"))
        for k in removed_keys:
            data.pop(k, None)
        if not open_mode and "licensing" in data:
            data["licensing"] = (
                "Публичный ключ проверки подписи лицензий"
                if lang == "ru"
                else "Public key for license signature verification"
            )
        dict_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
PY

# 5. Пересобираем фронтенд-бандлы и документацию архитектуры внутри пакета
if [ -x "${PROJECT_DIR}/.venv/bin/python" ]; then
    "${PROJECT_DIR}/.venv/bin/python" "${TARGET_DIR}/build_assets.py"
    "${PROJECT_DIR}/.venv/bin/python" "${TARGET_DIR}/gen_arch.py"
fi

# 6. Упаковываем в итоговый .tar.gz архив
ARCHIVE_PATH="${OUT_DIR}/${PKG_NAME}.tar.gz"
tar -czf "${ARCHIVE_PATH}" -C "${STAGE_DIR}" "${PKG_NAME}"

echo "[OK] Пакет успешно собран: ${ARCHIVE_PATH}"
