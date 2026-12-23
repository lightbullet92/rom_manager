from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
import json

from backend.core.audit import record_audit
from backend.core.license_manager import (
    LICENSE_FILE_PATH,
    get_hardware_id,
    get_license_status,
    verify_license_document,
)
from backend.modules.auth.dependencies import require_admin

router = APIRouter(dependencies=[Depends(require_admin)])

@router.get("/system/license")
async def read_system_license():
    return get_license_status()

@router.post("/system/license/upload")
async def upload_system_license(request: Request, file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Файл лицензии не выбран")

    raw_bytes = await file.read(128 * 1024)
    await file.close()

    try:
        lic_doc = json.loads(raw_bytes.decode("utf-8"))
        verified = verify_license_document(lic_doc, current_hwid=get_hardware_id())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Ошибка проверки лицензии: {exc}")

    LICENSE_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    LICENSE_FILE_PATH.write_text(json.dumps(lic_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    record_audit(
        request,
        action="license_activate",
        target=verified.get("license_id", "license.lic"),
        details=f"Org: {verified.get('organization')} ({verified.get('edition')})",
    )
    return verified

@router.delete("/system/license")
async def remove_system_license(request: Request):
    if LICENSE_FILE_PATH.exists():
        LICENSE_FILE_PATH.unlink()
    record_audit(request, action="license_remove", target="license.lic")
    return get_license_status()
