import json
import shutil
from pathlib import Path
import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from backend.core.audit import record_audit
from backend.core.config import IMG_DIR, SETTINGS_DIR
from backend.core.license_manager import require_feature
from backend.modules.admin.schemas import BrandingUpdate
from backend.modules.auth.dependencies import require_admin

router = APIRouter(dependencies=[Depends(require_admin)])

SETTINGS_FILE = SETTINGS_DIR / "settings.json"
ALLOWED_LOGO_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}

def _read_main_settings() -> dict:
    if not SETTINGS_FILE.exists():
        return {"app_title": "ROM Manager"}
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"app_title": "ROM Manager"}

def _write_main_settings(data: dict) -> None:
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

@router.get("/system/branding")
async def get_branding_settings():
    cfg = _read_main_settings()
    logo_path = IMG_DIR / "Logo.png"
    logo_v = int(logo_path.stat().st_mtime) if logo_path.exists() else 1
    return {
        "app_title": cfg.get("app_title") or "ROM Manager",
        "logo_url": f"/img/Logo.png?v={logo_v}",
    }

@router.post("/system/branding/title")
async def update_branding_title(payload: BrandingUpdate, request: Request):
    require_feature("branding")
    clean_title = payload.app_title.strip()
    if not clean_title:
        raise HTTPException(status_code=400, detail="Название приложения не может быть пустым")

    cfg = _read_main_settings()
    cfg["app_title"] = clean_title
    _write_main_settings(cfg)

    record_audit(request, action="branding_title_update", target="settings.json", details=clean_title)
    return {"status": "saved", "app_title": clean_title}

@router.post("/system/branding/logo")
async def upload_branding_logo(request: Request, file: UploadFile = File(...)):
    require_feature("branding")
    if not file.filename:
        raise HTTPException(status_code=400, detail="Файл логотипа не выбран")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_LOGO_EXTS:
        raise HTTPException(status_code=400, detail="Допустимые форматы логотипа: PNG, JPG, WEBP, SVG")

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    target_logo = IMG_DIR / "Logo.png"
    backup_logo = IMG_DIR / "Logo.default.png"

    if target_logo.exists() and not backup_logo.exists():
        shutil.copy2(target_logo, backup_logo)

    tmp_logo = IMG_DIR / ".Logo.png.tmp"
    try:
        async with aiofiles.open(tmp_logo, "wb") as out_f:
            while chunk := await file.read(512 * 1024):
                await out_f.write(chunk)
        await file.close()
        tmp_logo.replace(target_logo)
    except Exception as exc:
        if tmp_logo.exists():
            tmp_logo.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения логотипа: {exc}")

    record_audit(request, action="branding_logo_update", target="data/img/Logo.png", details=file.filename)
    return {"status": "uploaded", "logo_url": f"/img/Logo.png?v={int(target_logo.stat().st_mtime)}"}

@router.post("/system/branding/reset")
async def reset_branding_defaults(request: Request):
    cfg = _read_main_settings()
    cfg["app_title"] = "ROM Manager"
    _write_main_settings(cfg)

    target_logo = IMG_DIR / "Logo.png"
    backup_logo = IMG_DIR / "Logo.default.png"
    if backup_logo.exists():
        shutil.copy2(backup_logo, target_logo)

    record_audit(request, action="branding_reset", target="branding")
    logo_v = int(target_logo.stat().st_mtime) if target_logo.exists() else 1
    return {"status": "reset", "app_title": "ROM Manager", "logo_url": f"/img/Logo.png?v={logo_v}"}
