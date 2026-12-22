import asyncio
import os
import shutil
from pathlib import Path
from typing import Optional

from backend.core.config import FILES_DIR
from backend.core.task_queue import TaskItem, task_manager


async def pack_volumes_to_iso_files(
    task: TaskItem,
    work_dir: Path,
    archive_base_name: str,
    start_progress: float = 75.0,
    iso_output_dir: Optional[Path] = None,
) -> None:
    """Упаковывает каждый созданный том архива в отдельный ISO-образ в персональную папку пользователя."""
    if shutil.which("genisoimage") is None:
        raise RuntimeError("Утилита genisoimage не установлена (sudo apt install genisoimage)")

    target_folder = iso_output_dir or FILES_DIR
    target_folder.mkdir(parents=True, exist_ok=True)

    volumes = sorted(work_dir.glob(f"{archive_base_name}*"))
    total_vols = len(volumes)

    for idx, vol_file in enumerate(volumes, start=1):
        vol_iso_name = f"{vol_file.name}.iso"
        dest_iso = target_folder / vol_iso_name
        if dest_iso.exists():
            os.remove(dest_iso)

        pct = start_progress + (idx / max(total_vols, 1)) * (100.0 - start_progress)
        task_manager.update_progress(
            task.id, pct, f"Упаковка тома {idx}/{total_vols} в ISO ({vol_iso_name})..."
        )

        iso_cmd = [
            "genisoimage",
            "-V", f"PART_{idx:02d}_OF_{total_vols:02d}",
            "-iso-level", "3",       # Поддержка файлов > 2 ГБ (до 4+ ГБ для DVD/BD)
            "-joliet-long",          # Длинные имена в Joliet (до 103 символов вместо 64)
            "-J",                    # Совместимость с Windows (Joliet)
            "-R",                    # Совместимость с Linux/macOS (Rock Ridge)
            "-D",                    # Разрешить вложенность папок глубже 8 уровней
            "-allow-limited-size",   # Разрешить большие файлы в UDF/ISO
            "-input-charset", "utf-8",
            "-o", str(dest_iso),
            str(vol_file),
        ]
        iso_proc = await asyncio.create_subprocess_exec(
            *iso_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        await iso_proc.wait()
        if iso_proc.returncode != 0:
            raise RuntimeError(f"Не удалось создать ISO для тома {vol_file.name}")
