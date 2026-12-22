import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from backend.core.config import load_main_settings
from checks.check_env import check_python_packages, check_system_binaries
from checks.check_runtime import (
    check_configs_and_db,
    check_hardware_and_mounts,
    check_http_endpoints,
)
from checks.check_system import check_frontend_assets, check_os_permissions
from checks.reporter import CheckReporter

def main() -> None:
    print("=== Диагностика здоровья ROM Manager ===")
    cfg = load_main_settings()
    service_user = str(cfg.get("service_user", "rom_man"))
    domain = str(cfg.get("domain", "deb-rom"))
    nginx_port = int(cfg.get("port", 80))
    internal_port = int(cfg.get("internal_port", 2999))

    rep = CheckReporter()
    check_python_packages(rep)
    check_system_binaries(rep)
    check_os_permissions(rep, service_user)
    check_frontend_assets(rep)
    check_configs_and_db(rep)
    check_hardware_and_mounts(rep)
    check_http_endpoints(rep, domain, nginx_port, internal_port)

    print("\n=== Итог диагностики ===")
    print(f"Ошибок: {rep.errors} | Предупреждений: {rep.warnings}")
    sys.exit(1 if rep.errors > 0 else 0)

if __name__ == "__main__":
    main()
