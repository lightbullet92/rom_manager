import json
import sqlite3
import subprocess
import urllib.request
from pathlib import Path

from backend.core.config import (
    AUTH_CONFIG_PATH,
    BASE_DIR,
    MOUNTED_STATE_PATH,
    MOUNTS_CONFIG_PATH,
    MOUNTS_DIR,
    SETTINGS_DIR,
    get_database_path,
)
from checks.reporter import ERR, OK, WARN, CheckReporter


def check_configs_and_db(rep: CheckReporter) -> None:
    print("\n5. Проверка конфигураций и базы данных SQLite:")
    for cfg_path in (SETTINGS_DIR / "settings.json", AUTH_CONFIG_PATH, MOUNTS_CONFIG_PATH, MOUNTED_STATE_PATH):
        rel = cfg_path.relative_to(BASE_DIR)
        if not cfg_path.exists():
            rep.log(WARN, str(rel), "файл не создан")
            continue
        try:
            json.loads(cfg_path.read_text(encoding="utf-8"))
            rep.log(OK, str(rel), "валидный JSON")
        except json.JSONDecodeError as e:
            rep.log(ERR, str(rel), f"синтаксическая ошибка JSON: {e}")

    db_path = get_database_path()
    if not db_path.exists():
        rep.log(WARN, f"База данных {db_path.name}", "ещё не создана (создастся при старте сервиса)")
        return

    try:
        with sqlite3.connect(db_path) as conn:
            users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            admins_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1").fetchone()[0]
            audit_cnt = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
            rep.log(
                OK,
                f"SQLite ({db_path.name})",
                f"пользователей: {users_cnt} (админов: {admins_cnt}), записей аудита: {audit_cnt}",
            )
            if admins_cnt == 0:
                rep.log(WARN, "Администраторы", "нет ни одного активного администратора в БД")
    except sqlite3.Error as e:
        rep.log(ERR, f"SQLite ({db_path.name})", f"ошибка чтения БД: {e}")


def check_hardware_and_mounts(rep: CheckReporter) -> None:
    print("\n6. Проверка оптических приводов и сетевых шар:")
    sr_devs = sorted(Path("/dev").glob("sr*"))
    if sr_devs:
        rep.log(OK, "Оптические приводы", ", ".join(str(d) for d in sr_devs))
    else:
        rep.log(WARN, "Оптические приводы", "устройства /dev/sr* не обнаружены (физические приводы не подключены)")

    if MOUNTS_CONFIG_PATH.exists():
        try:
            mounts = json.loads(MOUNTS_CONFIG_PATH.read_text(encoding="utf-8"))
            for m in mounts:
                m_path = MOUNTS_DIR / m["name"]
                is_mnt = subprocess.run(["mountpoint", "-q", str(m_path)]).returncode == 0
                if is_mnt:
                    rep.log(OK, f"Шара '{m['name']}' ({m['source']})", "смонтирована")
                else:
                    lvl = WARN if m.get("auto_mount", True) else OK
                    rep.log(lvl, f"Шара '{m['name']}' ({m['source']})", "не смонтирована")
        except Exception:
            pass


def check_http_endpoints(rep: CheckReporter, domain: str, nginx_port: int, internal_port: int) -> None:
    print("\n7. Проверка сетевой доступности сервисов:")

    uvicorn_url = f"http://127.0.0.1:{internal_port}/api/health"
    try:
        with urllib.request.urlopen(uvicorn_url, timeout=3) as resp:
            if resp.status == 200:
                rep.log(OK, f"Бэкенд Uvicorn ({uvicorn_url})", "отвечает (200 OK)")
            else:
                rep.log(ERR, f"Бэкенд Uvicorn ({uvicorn_url})", f"код ответа {resp.status}")
    except Exception as e:
        rep.log(ERR, f"Бэкенд Uvicorn ({uvicorn_url})", f"недоступен ({e})")

    nginx_url = f"http://127.0.0.1:{nginx_port}/api/health"
    try:
        req = urllib.request.Request(nginx_url, headers={"Host": domain})
        with urllib.request.urlopen(req, timeout=3) as resp:
            if resp.status == 200:
                rep.log(OK, f"Прокси Nginx (http://{domain}:{nginx_port})", "отвечает (200 OK)")
            else:
                rep.log(ERR, f"Прокси Nginx (http://{domain}:{nginx_port})", f"код ответа {resp.status}")
    except Exception as e:
        rep.log(ERR, f"Прокси Nginx (http://{domain}:{nginx_port})", f"недоступен ({e})")
