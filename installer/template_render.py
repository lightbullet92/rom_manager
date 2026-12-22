from pathlib import Path
from typing import Any, Dict

from backend.core.config import BACKEND_DIR, BASE_DIR, SETTINGS_DIR
from installer.config_setup import build_proxy_env_line

TEMPLATES_DIR = BACKEND_DIR / "templates"


def _render_file(template_path: Path, output_path: Path, replacements: Dict[str, str]) -> None:
    if not template_path.exists():
        print(f"  [WARN] Шаблон не найден: {template_path.relative_to(BASE_DIR)}")
        return

    content = template_path.read_text(encoding="utf-8")
    for key, val in replacements.items():
        content = content.replace(f"{{{{{key}}}}}", val)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(f"  [OK] Сгенерирован {output_path.relative_to(BASE_DIR)}")


def render_service_configs(settings: Dict[str, Any]) -> None:
    """Генерирует рабочие конфиги Nginx и systemd из шаблонов в backend/templates/."""
    project_path = str(settings.get("project_path") or BASE_DIR)
    replacements = {
        "APP_NAME": str(settings.get("app_name", "ROM Manager")),
        "DOMAIN": str(settings.get("domain", "deb-rom")),
        "PORT": str(settings.get("port", 80)),
        "INTERNAL_PORT": str(settings.get("internal_port", 2999)),
        "SERVICE_USER": str(settings.get("service_user", "rom_man")),
        "PROJECT_PATH": project_path,
        "PROXY_ENV": build_proxy_env_line(),
    }

    _render_file(
        TEMPLATES_DIR / "nginx" / "rom_man.conf.tpl",
        SETTINGS_DIR / "nginx" / "rom_man.conf",
        replacements,
    )
    _render_file(
        TEMPLATES_DIR / "systemd" / "rom_man.service.tpl",
        SETTINGS_DIR / "systemd" / "rom_man.service",
        replacements,
    )
