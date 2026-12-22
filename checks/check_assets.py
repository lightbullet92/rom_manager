from backend.core.config import BASE_DIR, FRONTEND_DIR, IMG_DIR
from checks.reporter import ERR, OK, WARN, CheckReporter

def check_frontend_assets(rep: CheckReporter) -> None:
    print("\n4. Проверка компонентов фронтенда:")
    required_files = [
        FRONTEND_DIR / "pages" / "templates" / "base.html",
        FRONTEND_DIR / "pages" / "parts" / "header.html",
        FRONTEND_DIR / "pages" / "parts" / "nav.html",
        FRONTEND_DIR / "pages" / "parts" / "footer.html",
        FRONTEND_DIR / "pages" / "parts" / "modal_disc_contents.html",
        FRONTEND_DIR / "pages" / "parts" / "modal_delete_confirm.html",
        FRONTEND_DIR / "scripts" / "utils.js",
        FRONTEND_DIR / "scripts" / "ws_client.js",
        FRONTEND_DIR / "scripts" / "storage" / "storage_upload.js",
        FRONTEND_DIR / "scripts" / "storage" / "storage_fs_actions.js",
        FRONTEND_DIR / "scripts" / "storage" / "storage_delete.js",
        FRONTEND_DIR / "scripts" / "storage" / "storage_iso_actions.js",
        FRONTEND_DIR / "scripts" / "dist" / "drives.js",
        FRONTEND_DIR / "scripts" / "dist" / "images.js",
        FRONTEND_DIR / "scripts" / "dist" / "storage.js",
        FRONTEND_DIR / "scripts" / "dist" / "tasks.js",
        FRONTEND_DIR / "scripts" / "dist" / "settings.js",
        FRONTEND_DIR / "scripts" / "dist" / "login.js",
        FRONTEND_DIR / "styles" / "base.css",
        FRONTEND_DIR / "styles" / "nav.css",
        FRONTEND_DIR / "styles" / "footer.css",
        FRONTEND_DIR / "styles" / "dist" / "modals.css",
        FRONTEND_DIR / "styles" / "dist" / "markdown.css",
        FRONTEND_DIR / "styles" / "dist" / "storage.css",
        FRONTEND_DIR / "styles" / "dist" / "settings.css",
        FRONTEND_DIR / "styles" / "dist" / "images.css",
    ]
    missing = [f.relative_to(BASE_DIR).as_posix() for f in required_files if not f.exists()]
    if not missing:
        rep.log(OK, "Модульные шаблоны, скрипты и собранные бандлы", "все ключевые файлы на месте")
    else:
        rep.log(ERR, "Отсутствуют файлы фронтенда", ", ".join(missing))

    logo_path = IMG_DIR / "Logo.png"
    if logo_path.exists():
        rep.log(OK, "Логотип data/img/Logo.png", "найден")
    else:
        rep.log(WARN, "Логотип data/img/Logo.png", "отсутствует")
