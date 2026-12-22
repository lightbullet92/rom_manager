import asyncio
import re
import shutil
from typing import Any, Dict, List

async def _run_isoinfo(args: list[str]) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        "isoinfo",
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    code = proc.returncode if proc.returncode is not None else -1
    return code, stdout.decode("utf-8", errors="replace")

def _parse_isoinfo_listing(raw_output: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    current_dir = "/"

    for line in raw_output.splitlines():
        line_stripped = line.strip()
        if not line_stripped:
            continue

        if line_stripped.startswith("Directory listing of "):
            dir_part = line_stripped[len("Directory listing of "):].strip()
            current_dir = dir_part if dir_part.startswith("/") else f"/{dir_part}"
            if not current_dir.endswith("/"):
                current_dir += "/"
            continue

        m = re.match(
            r"^([d\-])[rwxst\-]{9}\s+\d+\s+\d+\s+\d+\s+(\d+)\s+\w+\s+\d+\s+\d+\s+\[\s*\d+\s+\d+\]\s+(.+)$",
            line_stripped,
        )
        if not m:
            continue

        kind, size_str, raw_name = m.group(1), m.group(2), m.group(3).strip()
        clean_name = re.sub(r";\d+$", "", raw_name)
        if clean_name in (".", ".."):
            continue

        is_dir = kind == "d"
        full_path = f"{current_dir}{clean_name}"
        entries.append({
            "name": clean_name,
            "path": full_path,
            "is_dir": is_dir,
            "size_bytes": 0 if is_dir else int(size_str),
        })

    entries.sort(key=lambda x: (x["path"].count("/"), not x["is_dir"], x["path"].lower()))
    return entries

async def read_disc_contents(device: str) -> List[Dict[str, Any]]:
    """Считывает дерево файлов и папок с оптического диска через isoinfo (Joliet / Rock Ridge / ISO9660)."""
    if not shutil.which("isoinfo"):
        raise RuntimeError("Утилита isoinfo не установлена (пакет genisoimage)")

    # Пробуем сначала Joliet (-J -l), затем Rock Ridge (-R -l), затем базовый ISO9660 (-l)
    for flags in (["-J", "-l", "-i", device], ["-R", "-l", "-i", device], ["-l", "-i", device]):
        code, out = await _run_isoinfo(flags)
        if code == 0 and "Directory listing of" in out:
            parsed = _parse_isoinfo_listing(out)
            if parsed:
                return parsed

    raise RuntimeError("Не удалось прочитать оглавление диска (возможно, диск пустой или не в формате ISO9660)")
