import asyncio
import io
import json
import shutil
import zipfile
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from backend.core.audit import record_audit
from backend.core.config import SETTINGS_DIR, TEMP_BUILD_DIR
from backend.core.license_manager import require_feature
from backend.core.task_queue import task_manager
from backend.modules.admin.schemas import NetworkBr0Update
from backend.modules.admin.system_metrics import collect_system_status
from backend.modules.admin.system_network import (
    build_br0_file_content,
    delayed_reconfigure_br0,
    get_active_br0_runtime,
    parse_br0_config,
    save_and_apply_br0,
)
from backend.modules.auth.dependencies import require_admin

router = APIRouter(dependencies=[Depends(require_admin)])

async def _delayed_systemctl(action: str) -> None:
    await asyncio.sleep(1.0)
    if action == "restart_service":
        cmd = ["sudo", "/usr/bin/systemctl", "restart", "rom_man.service"]
    elif action == "reboot":
        cmd = ["sudo", "/usr/bin/systemctl", "reboot"]
    else:
        cmd = ["sudo", "/usr/bin/systemctl", "poweroff"]
    await asyncio.create_subprocess_exec(*cmd)

@router.get("/system/status")
async def get_system_status():
    status = collect_system_status()
    status["network"] = {
        "config": parse_br0_config(),
        "runtime": await get_active_br0_runtime(),
    }
    return status

@router.post("/system/network")
async def update_network_br0(
    payload: NetworkBr0Update,
    request: Request,
    background_tasks: BackgroundTasks,
):
    require_feature("network_br0")
    try:
        content = build_br0_file_content(
            mode=payload.mode,
            bridge_ports=payload.bridge_ports,
            address=payload.address,
            netmask=payload.netmask,
            gateway=payload.gateway,
            dns_nameservers=payload.dns_nameservers,
        )
        await save_and_apply_br0(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    details = f"Mode: {payload.mode.upper()}"
    if payload.mode == "static":
        details += f", IP: {payload.address}/{payload.netmask}"

    record_audit(request, action="network_update", target="br0", details=details)
    background_tasks.add_task(delayed_reconfigure_br0)
    return {"status": "applying", "mode": payload.mode, "new_ip": payload.address if payload.mode == "static" else ""}

@router.post("/system/cleanup-tmp")
async def cleanup_temp_build_dir(request: Request):
    if task_manager.is_device_busy("iso-builder") or task_manager.is_device_busy("archiver"):
        raise HTTPException(status_code=409, detail="Дождитесь завершения активной сборки ISO или архивации")

    removed = 0
    if TEMP_BUILD_DIR.exists():
        for entry in TEMP_BUILD_DIR.iterdir():
            try:
                if entry.is_dir():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
                removed += 1
            except OSError:
                continue

    record_audit(request, action="system_cleanup_tmp", target="data/tmp_iso_build", details=f"Removed: {removed}")
    return {"status": "cleaned", "removed_items": removed}

@router.get("/system/diagnostics-bundle")
async def download_diagnostics_bundle(request: Request):
    main_cfg = SETTINGS_DIR / "settings.json"
    auth_cfg = SETTINGS_DIR / "auth.json"
    mounts_cfg = SETTINGS_DIR / "mounts.json"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "system_status.json",
            json.dumps(collect_system_status(), ensure_ascii=False, indent=2),
        )
        zf.writestr(
            "network_br0.json",
            json.dumps(parse_br0_config(), ensure_ascii=False, indent=2),
        )

        if main_cfg.exists():
            zf.writestr("settings.json", main_cfg.read_text(encoding="utf-8"))

        if auth_cfg.exists():
            auth_data = json.loads(auth_cfg.read_text(encoding="utf-8"))
            auth_data.pop("secret_key", None)
            zf.writestr("auth_sanitized.json", json.dumps(auth_data, ensure_ascii=False, indent=2))

        if mounts_cfg.exists():
            mnt_data = json.loads(mounts_cfg.read_text(encoding="utf-8"))
            for cfg in mnt_data.values():
                if isinstance(cfg, dict) and cfg.get("password"):
                    cfg["password"] = "***"
            zf.writestr("mounts_sanitized.json", json.dumps(mnt_data, ensure_ascii=False, indent=2))

        proc = await asyncio.create_subprocess_exec(
            "sudo", "/usr/bin/journalctl", "-u", "rom_man.service", "-n", "500", "--no-pager",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        logs_out, _ = await proc.communicate()
        zf.writestr("rom_man_service.log", logs_out.decode("utf-8", errors="replace"))

    buf.seek(0)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    record_audit(request, action="system_diagnostics_download", target="diagnostics_bundle")
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="rom_manager_diag_{stamp}.zip"'},
    )

@router.post("/system/power/{action}")
async def control_system_power(
    action: str,
    request: Request,
    background_tasks: BackgroundTasks,
):
    if action not in ("restart_service", "reboot", "poweroff"):
        raise HTTPException(status_code=400, detail="Недопустимое действие")

    record_audit(request, action=f"system_{action}", target="server")
    background_tasks.add_task(_delayed_systemctl, action)
    return {"status": "scheduled", "action": action}
