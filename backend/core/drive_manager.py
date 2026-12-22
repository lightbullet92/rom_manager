import asyncio
import fcntl
import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List

CDROM_DRIVE_STATUS = 0x5326
CDS_DISC_OK = 4

class DriveManager:
    @staticmethod
    async def _run_cmd(*args: str) -> tuple[int, str]:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await proc.communicate()
        return (proc.returncode if proc.returncode is not None else -1), stdout.decode("utf-8", errors="replace")

    @staticmethod
    def _has_physical_disc(device: str) -> bool:
        """Проверяет через ioctl ядра Linux (CDROM_DRIVE_STATUS), вставлен ли носитель в привод."""
        fd = -1
        try:
            fd = os.open(device, os.O_RDONLY | os.O_NONBLOCK)
            status = fcntl.ioctl(fd, CDROM_DRIVE_STATUS)
            return status == CDS_DISC_OK
        except OSError:
            return False
        finally:
            if fd >= 0:
                os.close(fd)

    async def _check_disc_blank(self, device: str, fstype: str, label: str, size_bytes: int) -> bool:
        """Определяет, является ли вставленный диск чистой болванкой под запись."""
        if fstype or label:
            return False

        if shutil.which("dvd+rw-mediainfo"):
            code, out = await self._run_cmd("dvd+rw-mediainfo", device)
            if code == 0:
                if "Disc status:           blank" in out or "Disc status: blank" in out:
                    return True
                if "Disc status:           complete" in out or "Disc status:           appendable" in out:
                    return False

        return size_bytes in (0, 2048, 1024 * 1024 * 1024)

    async def get_drives(self) -> List[Dict[str, Any]]:
        """Возвращает список оптических приводов (/dev/sr*) и информацию об их состоянии."""
        if not any(Path("/dev").glob("sr*")):
            return []

        code, out = await self._run_cmd(
            "lsblk", "-J", "-b", "-o", "NAME,PATH,TYPE,VENDOR,MODEL,SIZE,FSTYPE,LABEL"
        )
        if code != 0:
            return []

        try:
            data = json.loads(out)
        except json.JSONDecodeError:
            return []

        drives: List[Dict[str, Any]] = []
        for dev in data.get("blockdevices", []):
            if dev.get("type") != "rom":
                continue

            path = dev.get("path") or f"/dev/{dev.get('name')}"
            vendor = (dev.get("vendor") or "").strip()
            model = (dev.get("model") or "Optical Drive").strip()

            if vendor and model.lower().startswith(vendor.lower()):
                vendor = ""

            has_disc = await asyncio.to_thread(self._has_physical_disc, path)
            raw_size = int(dev.get("size") or 0) if has_disc else 0
            fstype = (dev.get("fstype") or "").strip() if has_disc else ""
            label = (dev.get("label") or "").strip() if has_disc else ""
            is_blank = False

            if has_disc:
                is_blank = await self._check_disc_blank(path, fstype, label, raw_size)
                if is_blank:
                    raw_size = 0

            drives.append({
                "path": path,
                "vendor": vendor,
                "model": model,
                "has_disc": has_disc,
                "is_blank": is_blank,
                "size_bytes": raw_size,
                "fstype": fstype,
                "label": label,
            })

        return drives

    async def eject(self, device: str) -> tuple[bool, str]:
        code, out = await self._run_cmd("eject", device)
        return code == 0, out.strip()

    async def load_tray(self, device: str) -> tuple[bool, str]:
        code, out = await self._run_cmd("eject", "-t", device)
        return code == 0, out.strip()

    async def load(self, device: str) -> tuple[bool, str]:
        return await self.load_tray(device)
