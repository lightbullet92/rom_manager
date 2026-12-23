from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.core.license_manager import require_feature
from backend.modules.storage.mount_manager import MountManager
from backend.modules.storage.schemas import MountCreateRequest
from backend.modules.storage.storage_utils import get_request_user_info

router = APIRouter()
mount_mgr = MountManager()

@router.get("/mounts")
async def list_mounts_endpoint(request: Request):
    _, safe_user, is_admin = get_request_user_info(request)
    return {"mounts": await mount_mgr.list_mounts(safe_user, is_admin=is_admin)}

@router.post("/mounts")
async def create_mount_endpoint(payload: MountCreateRequest, request: Request):
    require_feature("smb_nfs")
    _, safe_user, _ = get_request_user_info(request)

    ok, msg = await mount_mgr.mount_share(
        owner=safe_user,
        name=payload.name,
        protocol=payload.protocol,
        source=payload.source,
        username=payload.username or "",
        password=payload.password or "",
        domain=payload.domain or "",
        options=payload.options or "",
        auto_mount=payload.auto_mount,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    record_audit(
        request,
        action="mount_add",
        target=f"{safe_user}/{payload.name}",
        details=f"{payload.protocol.upper()} -> {payload.source}",
    )
    return {"status": "mounted", "message": msg}

@router.post("/mounts/{name}/{action}")
async def toggle_mount_endpoint(name: str, action: str, request: Request, owner: str = ""):
    if action not in ("mount", "unmount"):
        raise HTTPException(status_code=400, detail="Неизвестное действие")

    if action == "mount":
        require_feature("smb_nfs")

    _, safe_user, is_admin = get_request_user_info(request)
    target_owner = owner.strip() if (owner.strip() and is_admin) else safe_user

    if action == "mount":
        ok, msg = await mount_mgr.remount_saved(target_owner, name)
    else:
        ok, msg = await mount_mgr.unmount_share(target_owner, name, remove_config=False)

    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    record_audit(request, action=f"mount_{action}", target=f"{target_owner}/{name}")
    return {"status": action + "ed", "message": msg}

@router.delete("/mounts/{name}")
async def delete_mount_endpoint(name: str, request: Request, owner: str = ""):
    _, safe_user, is_admin = get_request_user_info(request)
    target_owner = owner.strip() if (owner.strip() and is_admin) else safe_user

    ok, msg = await mount_mgr.unmount_share(target_owner, name, remove_config=True)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    record_audit(request, action="mount_delete", target=f"{target_owner}/{name}")
    return {"status": "deleted", "message": msg}
