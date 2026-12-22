import asyncio
import os
import re
import shutil
from pathlib import Path

from backend.core.task_queue import TaskItem, task_manager

async def run_genisoimage(
    task: TaskItem,
    source_dir: Path,
    target_iso: Path,
    volume_label: str,
) -> None:
    """Запускает genisoimage с поддержкой длинных русских имён, глубокой вложенности и файлов >2 ГБ."""
    if shutil.which("genisoimage") is None:
        raise RuntimeError("Утилита genisoimage не установлена (sudo apt install genisoimage)")

    clean_label = re.sub(r"[^\w\-]", "_", volume_label.strip())[:32] or "ROM_ARCHIVE"
    cmd = [
        "genisoimage",
        "-V", clean_label,
        "-iso-level", "3",
        "-J",
        "-joliet-long",
        "-R",
        "-D",
        "-allow-limited-size",
        "-input-charset", "utf-8",
        "-o", str(target_iso),
        str(source_dir),
    ]

    task_manager.update_progress(task.id, 5.0, f"Подготовка образа {target_iso.name}...")
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )

    try:
        while True:
            assert proc.stdout is not None
            chunk = await proc.stdout.read(256)
            if not chunk:
                break
            text = chunk.decode("utf-8", errors="replace")
            match = re.search(r"(\d+(?:\.\d+)?)%\s+done", text)
            if match:
                pct = float(match.group(1))
                task_manager.update_progress(task.id, pct, f"Сборка ISO: {pct:.1f}%")

        await proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"Ошибка genisoimage (код {proc.returncode})")
    except asyncio.CancelledError:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()
        if target_iso.exists():
            os.remove(target_iso)
        raise
    except Exception:
        if target_iso.exists():
            os.remove(target_iso)
        raise
