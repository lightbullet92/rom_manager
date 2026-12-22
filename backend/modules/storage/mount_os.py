import asyncio
import os
import tempfile
from pathlib import Path

from backend.core.config import load_main_settings

async def is_path_mounted(mount_point: Path) -> bool:
    """Проверяет, примонтирована ли точка монтирования на уровне ОС."""
    return await asyncio.to_thread(os.path.ismount, str(mount_point))

async def _run_sudo_cmd(*args: str) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        "sudo",
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    code = proc.returncode if proc.returncode is not None else -1
    return code, stdout.decode("utf-8", errors="replace").strip()

async def run_mount(
    mount_point: Path,
    protocol: str,
    source: str,
    username: str = "",
    password: str = "",
    domain: str = "",
    options: str = "",
) -> tuple[bool, str]:
    """Монтирует сетевую шару SMB/CIFS или NFS от имени сервисного пользователя."""
    cfg = load_main_settings()
    service_user = str(cfg.get("service_user", "rom_man"))
    proto = protocol.strip().lower()

    cred_path: Path | None = None
    try:
        if proto == "smb":
            opts = [f"uid={service_user}", "iocharset=utf8"]
            if username:
                fd, tmp_name = tempfile.mkstemp(prefix="rom_smb_", text=True)
                cred_path = Path(tmp_name)
                os.chmod(cred_path, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(f"username={username}\n")
                    f.write(f"password={password}\n")
                    if domain:
                        f.write(f"domain={domain}\n")
                opts.append(f"credentials={cred_path}")
            else:
                opts.append("guest")

            if options:
                opts.append(options.strip())

            code, out = await _run_sudo_cmd(
                "mount", "-t", "cifs", source, str(mount_point), "-o", ",".join(opts)
            )
            if code != 0:
                return False, out or "Не удалось подключить SMB-шару"
            return True, ""

        if proto == "nfs":
            cmd = ["mount", "-t", "nfs"]
            if options:
                cmd.extend(["-o", options.strip()])
            cmd.extend([source, str(mount_point)])

            code, out = await _run_sudo_cmd(*cmd)
            if code != 0:
                return False, out or "Не удалось подключить NFS-шару"
            return True, ""

        return False, f"Неподдерживаемый протокол: {protocol}"
    finally:
        if cred_path and cred_path.exists():
            os.remove(cred_path)

async def run_umount(mount_point: Path) -> tuple[bool, str]:
    """Отключает примонтированную сетевую шару."""
    code, out = await _run_sudo_cmd("umount", str(mount_point))
    if code != 0:
        code_lazy, out_lazy = await _run_sudo_cmd("umount", "-l", str(mount_point))
        if code_lazy != 0:
            return False, out or out_lazy or "Не удалось отключить сетевую шару"
    return True, ""
