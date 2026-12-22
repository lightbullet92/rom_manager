import asyncio
import re
import shutil

from backend.core.drive_manager import DriveManager
from backend.core.task_queue import TaskItem, task_manager
from backend.modules.burner.utils import detect_media_type

drive_manager = DriveManager()

async def erase_disc_worker(task: TaskItem, device: str, mode: str, eject_after: bool):
    """Фоновая задача очистки CD-RW (wodim) или DVD-RW (dvd+rw-format)."""
    task_manager.update_progress(task.id, 5.0, "Определение типа носителя...")
    media_type = await detect_media_type(device)

    if media_type == "dvd":
        if shutil.which("dvd+rw-format") is None:
            raise RuntimeError("Утилита dvd+rw-format не установлена (пакет dvd+rw-tools)")
        flag = "-blank=full" if mode == "full" else "-blank"
        cmd = ["dvd+rw-format", flag, device]
        label = "DVD-RW"
    else:
        if shutil.which("wodim") is None:
            raise RuntimeError("Утилита wodim не установлена")
        blank_arg = "blank=all" if mode == "full" else "blank=fast"
        cmd = ["wodim", f"dev={device}", "-v", blank_arg]
        label = "CD-RW"

    task_manager.update_progress(task.id, 15.0, f"Очистка {label} ({mode})...")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )

    buffer = ""
    last_lines = []

    try:
        while True:
            assert proc.stdout is not None
            chunk = await proc.stdout.read(256)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")
            lines = re.split(r"[\r\n]+", buffer)
            buffer = lines[-1]

            for line in lines[:-1]:
                clean = line.strip()
                if clean:
                    last_lines.append(clean)
                    if len(last_lines) > 10:
                        last_lines.pop(0)

                m = re.search(r"([\d.]+)%", clean)
                if m:
                    pct = float(m.group(1))
                    task_manager.update_progress(task.id, pct, f"Очистка {label}: {pct:.1f}%")

        await proc.wait()
        if proc.returncode != 0:
            detail = " | ".join(last_lines[-3:]) if last_lines else f"Код возврата {proc.returncode}"
            raise RuntimeError(f"Не удалось очистить диск (убедитесь, что это RW): {detail}")

        if eject_after:
            await drive_manager.eject(device)

    except asyncio.CancelledError:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()
        raise
