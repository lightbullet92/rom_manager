from typing import Optional
from fastapi import APIRouter, HTTPException, Request

from backend.core.audit import record_audit
from backend.modules.storage.schemas import MountCreateRequest
from backend.modules.storage.storage_utils import get_request_user_info, mount_manager

router = APIRouter()


@router.get("/mounts")
async def get_mounts(request: Request):
    raw_user, _, is_admin = get_request_user_info(request)
    mounts = await mount_manager.list_mounts(username=raw_user, is_admin=is_admin)
    return {"mounts": mounts}


@router.post("/mounts")
async def add_and_mount(payload: MountCreateRequest, request: Request):
    raw_user, _, _ = get_request_user_info(request)
    ok, err = await mount_manager.mount_share(
        owner=raw_user,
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
        raise HTTPException(status_code=400, detail=err)

    record_audit(
        request,
        action="mount_add",
        target=f"{raw_user}:{payload.name}",
        details=f"{payload.protocol.upper()}: {payload.source}",
    )
    return {"status": "mounted", "name": payload.name}


@router.post("/mounts/{name}/mount")
async def mount_existing(name: str, request: Request, owner: Optional[str] = None):
    raw_user, _, is_admin = get_request_user_info(request)
    target_owner = owner if (is_admin and owner) else raw_user

    ok, err = await mount_manager.remount_saved(target_owner, name)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    record_audit(request, action="mount_connect", target=f"{target_owner}:{name}")
    return {"status": "mounted", "name": name}


@router.post("/mounts/{name}/unmount")
async def unmount_existing(name: str, request: Request, owner: Optional[str] = None):
    raw_user, _, is_admin = get_request_user_info(request)
    target_owner = owner if (is_admin and owner) else raw_user

    ok, err = await mount_manager.unmount_share(target_owner, name, remove_config=False)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    record_audit(request, action="mount_disconnect", target=f"{target_owner}:{name}")
    return {"status": "unmounted", "name": name}


@router.delete("/mounts/{name}")
async def delete_mount(name: str, request: Request, owner: Optional[str] = None):
    raw_user, _, is_admin = get_request_user_info(request)
    target_owner = owner if (is_admin and owner) else raw_user

    ok, err = await mount_manager.unmount_share(target_owner, name, remove_config=True)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    record_audit(request, action="mount_delete", target=f"{target_owner}:{name}")
    return {"status": "deleted", "name": name}
