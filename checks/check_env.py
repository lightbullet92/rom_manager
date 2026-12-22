import importlib
import shutil

from checks.reporter import ERR, OK, WARN, CheckReporter


def check_python_packages(rep: CheckReporter) -> None:
    print("\n1. Проверка Python-библиотек и сборки FastAPI:")
    packages = [
        "fastapi",
        "uvicorn",
        "jinja2",
        "aiofiles",
        "pydantic",
        "itsdangerous",
        "passlib",
        "bcrypt",
        "ldap3",
        "markdown",
    ]
    for pkg in packages:
        try:
            importlib.import_module(pkg)
            rep.log(OK, pkg)
        except ImportError:
            rep.log(ERR, pkg, "не установлен в текущем .venv")

    try:
        importlib.import_module("backend.main")
        rep.log(OK, "Импорт backend.main", "приложение инициализировано без ошибок")
    except Exception as e:
        rep.log(ERR, "Импорт backend.main", f"ошибка инициализации приложения: {e}")


def check_system_binaries(rep: CheckReporter) -> None:
    print("\n2. Проверка системных утилит:")
    tools = {
        "eject": "обязательна (управление лотком)",
        "wodim": "обязательна (запись CD и очистка CD-RW)",
        "growisofs": "обязательна (запись DVD/BD)",
        "dvd+rw-format": "обязательна (очистка DVD-RW)",
        "dvd+rw-mediainfo": "рекомендуется (определение типа диска)",
        "ddrescue": "рекомендуется (снятие ISO с повреждённых дисков)",
        "genisoimage": "обязательна (сборка ISO из файлов)",
        "7z": "обязательна (многотомная архивация и распаковка)",
        "mount.cifs": "для сетевых папок SMB/Windows",
        "mount.nfs": "для сетевых папок NFS",
    }
    for tool, desc in tools.items():
        path = shutil.which(tool)
        if path:
            rep.log(OK, f"{tool:<18}", path)
        else:
            lvl = ERR if "обязательна" in desc else WARN
            rep.log(lvl, f"{tool:<18}", f"не найдена ({desc})")
