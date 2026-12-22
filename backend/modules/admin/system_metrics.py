import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict

from backend.core.config import DATA_DIR, FILES_DIR, TEMP_BUILD_DIR

def _read_uptime_seconds() -> int:
    try:
        raw = Path("/proc/uptime").read_text(encoding="utf-8").split()[0]
        return int(float(raw))
    except Exception:
        return 0

def _read_memory_info() -> Dict[str, int]:
    mem: Dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                val_kb = int(parts[1].strip().split()[0])
                mem[key] = val_kb * 1024
    except Exception:
        return {"total": 0, "used": 0, "available": 0}

    total = mem.get("MemTotal", 0)
    avail = mem.get("MemAvailable", mem.get("MemFree", 0))
    used = max(total - avail, 0)
    return {"total": total, "used": used, "available": avail}

def _calc_dir_size(folder: Path) -> int:
    if not folder.exists():
        return 0
    total = 0
    for root, _, files in os.walk(folder):
        for fname in files:
            try:
                total += (Path(root) / fname).stat().st_size
            except OSError:
                continue
    return total

def collect_system_status() -> Dict[str, Any]:
    try:
        load1, load5, load15 = os.getloadavg()
    except OSError:
        load1, load5, load15 = 0.0, 0.0, 0.0

    disk = shutil.disk_usage(DATA_DIR)
    mem = _read_memory_info()

    return {
        "hostname": os.uname().nodename,
        "uptime_sec": _read_uptime_seconds(),
        "load_avg": [round(load1, 2), round(load5, 2), round(load15, 2)],
        "cpu_count": os.cpu_count() or 1,
        "memory": mem,
        "disk": {
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "files_dir_bytes": _calc_dir_size(FILES_DIR),
            "tmp_dir_bytes": _calc_dir_size(TEMP_BUILD_DIR),
        },
        "server_time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
