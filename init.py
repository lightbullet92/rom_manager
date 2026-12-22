import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from backend.core.database import init_db
from installer.config_setup import init_json_configs
from installer.template_render import render_service_configs


def main() -> None:
    print("=== Инициализация ROM Manager ===")
    settings = init_json_configs()
    render_service_configs(settings)
    init_db()
    print("  [OK] База данных SQLite инициализирована")
    print("=== Готово! ===")


if __name__ == "__main__":
    main()
