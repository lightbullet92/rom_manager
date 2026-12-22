import grp
import os
import pwd
from pathlib import Path

from backend.core.config import (
    BASE_DIR,
    DATA_DIR,
    FILES_DIR,
    FRONTEND_DIR,
    MOUNTS_DIR,
    SETTINGS_DIR,
)
from checks.check_assets import check_frontend_assets
from checks.check_docs import check_documentation_and_dicts
from checks.reporter import ERR, OK, WARN, CheckReporter

def check_os_permissions(rep: CheckReporter, service_user: str) -> None:
    print("\n3. Проверка пользователя, групп и прав доступа:")
    try:
        pw = pwd.getpwnam(service_user)
        rep.log(OK, f"Пользователь '{service_user}'", f"UID={pw.pw_uid}, GID={pw.pw_gid}")
    except KeyError:
        rep.log(ERR, f"Пользователь '{service_user}'", "не найден в системе")
        return

    try:
        cdrom_grp = grp.getgrnam("cdrom")
        in_cdrom = (pw.pw_gid == cdrom_grp.gr_gid) or (service_user in cdrom_grp.gr_mem)
        if in_cdrom:
            rep.log(OK, "Доступ к приводам (группа cdrom)", "настроен")
        else:
            rep.log(ERR, "Доступ к приводам (группа cdrom)", f"добавьте: usermod -aG cdrom {service_user}")
    except KeyError:
        rep.log(WARN, "Группа cdrom", "не найдена в /etc/group")

    sudoers_file = Path("/etc/sudoers.d/rom_manager")
    if sudoers_file.exists():
        rep.log(OK, "Файл /etc/sudoers.d/rom_manager", "существует")
    else:
        rep.log(WARN, "Файл /etc/sudoers.d/rom_manager", "не найден (монтирование SMB/NFS может не работать)")

    for folder in (DATA_DIR, FILES_DIR, MOUNTS_DIR, SETTINGS_DIR, FRONTEND_DIR):
        if not folder.exists():
            rep.log(ERR, f"Директория {folder.relative_to(BASE_DIR)}", "отсутствует")
            continue
        if folder.stat().st_uid == pw.pw_uid:
            rep.log(OK, f"Права на {folder.relative_to(BASE_DIR)}/", f"владелец {service_user}")
        else:
            rep.log(
                ERR,
                f"Права на {folder.relative_to(BASE_DIR)}/",
                "неверный владелец (выполните: ./fix_perms.sh)",
            )

    fix_script = BASE_DIR / "fix_perms.sh"
    if fix_script.exists() and os.access(fix_script, os.X_OK):
        rep.log(OK, "Скрипт fix_perms.sh", "существует и исполняемый")
    elif fix_script.exists():
        rep.log(WARN, "Скрипт fix_perms.sh", "нет прав на запуск (выполните: chmod +x fix_perms.sh)")
    else:
        rep.log(WARN, "Скрипт fix_perms.sh", "не найден")

    check_documentation_and_dicts(rep)
