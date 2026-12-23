import json
from pathlib import Path
from typing import Dict

INSTALLER_DIR = Path(__file__).resolve().parent
DICTS_BASE_DIR = INSTALLER_DIR / "arch_dicts"

IGNORE_NAMES = {
    ".git",
    ".venv",
    ".vscode",
    "__pycache__",
    ".pytest_cache",
    ".DS_Store",
    "private_key.pem",
    "issued",
    "releases",
    "license.lic",
    "Logo.default.png",
    ".gitkeep",
}

NO_RECURSE_DIRS = {
    "data/db",
    "data/files",
    "data/img",
    "data/mounts",
    "data/content",
    "data/tmp_iso_build",
    "frontend/scripts/dist",
    "frontend/styles/dist",
}

def load_descriptions(lang: str) -> Dict[str, str]:
    """Загружает и объединяет все JSON-словари из installer/arch_dicts/<lang>/."""
    lang_dir = DICTS_BASE_DIR / lang
    if not lang_dir.exists() or not lang_dir.is_dir():
        return {}

    merged: Dict[str, str] = {}
    for json_file in sorted(lang_dir.glob("*.json"), key=lambda p: p.name.lower()):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged.update(data)
        except (json.JSONDecodeError, OSError):
            continue
    return merged

DESCRIPTIONS_RU: Dict[str, str] = load_descriptions("ru")
DESCRIPTIONS_EN: Dict[str, str] = load_descriptions("en")
