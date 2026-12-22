#!/usr/bin/env bash
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_USER="rom_man"

# 0. Автоматическая сборка фронтенда и пересборка ARCHITECTURE.md перед выдачей прав
if [ -x "${PROJECT_DIR}/.venv/bin/python" ]; then
    if [ -f "${PROJECT_DIR}/build_assets.py" ]; then
        "${PROJECT_DIR}/.venv/bin/python" "${PROJECT_DIR}/build_assets.py"
    fi
    if [ -f "${PROJECT_DIR}/gen_arch.py" ]; then
        "${PROJECT_DIR}/.venv/bin/python" "${PROJECT_DIR}/gen_arch.py"
    fi
fi

echo "=== Обновление прав доступа ROM Manager (${SERVICE_USER}) ==="

# 1. Корневые файлы проекта
chown "${SERVICE_USER}:${SERVICE_USER}" "${PROJECT_DIR}"
find "${PROJECT_DIR}" -maxdepth 1 -type f -exec chown "${SERVICE_USER}:${SERVICE_USER}" {} +

# 2. Код, конфиги, скрипты диагностики и фронтенд
for dir in backend frontend checks installer; do
    if [ -d "${PROJECT_DIR}/${dir}" ]; then
        chown -R "${SERVICE_USER}:${SERVICE_USER}" "${PROJECT_DIR}/${dir}"
    fi
done

# 3. Локальные директории внутри data/ (без захода внутрь сетевых шар data/mounts/*)
if [ -d "${PROJECT_DIR}/data" ]; then
    chown "${SERVICE_USER}:${SERVICE_USER}" "${PROJECT_DIR}/data"
    find "${PROJECT_DIR}/data" -maxdepth 1 -type f -exec chown "${SERVICE_USER}:${SERVICE_USER}" {} +

    for sub in db files img tmp_iso_build; do
        if [ -d "${PROJECT_DIR}/data/${sub}" ]; then
            chown -R "${SERVICE_USER}:${SERVICE_USER}" "${PROJECT_DIR}/data/${sub}"
        fi
    done

    if [ -d "${PROJECT_DIR}/data/mounts" ]; then
        chown "${SERVICE_USER}:${SERVICE_USER}" "${PROJECT_DIR}/data/mounts"
    fi
fi

echo "=== Права успешно обновлены ==="

# Если передан флаг --restart, сразу перезапускаем службу
if [[ "${1}" == "--restart" || "${1}" == "-r" ]]; then
    echo "Перезапуск rom_man.service..."
    systemctl restart rom_man.service
    echo "Служба перезапущена."
fi
