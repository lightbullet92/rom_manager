import hashlib
import os
from pathlib import Path
from typing import List

def get_hardware_id() -> str:
    """Вычисляет стабильный аппаратный ID сервера на базе machine-id, product_uuid и MAC-адресов."""
    parts: List[str] = []

    for sys_path in (
        Path("/etc/machine-id"),
        Path("/sys/class/dmi/id/product_uuid"),
        Path("/sys/class/dmi/id/board_serial"),
    ):
        try:
            if sys_path.exists():
                val = sys_path.read_text(encoding="utf-8", errors="ignore").strip().lower()
                if val and val != "none":
                    parts.append(val)
        except OSError:
            continue

    net_dir = Path("/sys/class/net")
    if net_dir.exists():
        for iface in sorted(net_dir.iterdir(), key=lambda p: p.name):
            if iface.name.startswith(("lo", "docker", "veth", "virbr", "tun", "tap")):
                continue
            addr_file = iface / "address"
            try:
                if addr_file.exists():
                    mac = addr_file.read_text(encoding="utf-8").strip().lower()
                    if mac and mac != "00:00:00:00:00:00":
                        parts.append(f"{iface.name}:{mac}")
            except OSError:
                continue

    if not parts:
        parts.append(os.uname().nodename)

    raw_fingerprint = "|".join(parts).encode("utf-8")
    digest = hashlib.sha256(raw_fingerprint).hexdigest()[:24]
    return "-".join(digest[i:i + 6] for i in range(0, 24, 6))
