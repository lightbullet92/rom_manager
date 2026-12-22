import asyncio
import re
import shutil
from pathlib import Path
from typing import Optional

from backend.core.drive_manager import DriveManager
from backend.core.task_queue import TaskItem, task_manager
from backend.modules.burner.utils import CD_MAX_BYTES

drive_manager = DriveManager()

async def burn_disc_worker(
    task: TaskItem,
    device: str,
    iso_path: Path,
    speed: Optional[int],
    eject_after: bool,
):
    """Фоновая задача записи ISO на CD (wodim) или DVD/BD (growisofs)."""
    file_size = iso_path.stat().st_size
    use_wodim = file_size <= CD_MAX_BYTES and shutil.which("wodim") is not None

    if use_wodim:
        cmd = ["wodim", f"dev={device}", "-v"]
        if speed:
            cmd.append(f"speed={speed}")
        if eject_after:
            cmd.append("-eject")
        cmd.append(str(iso_path))
    else:
        if shutil.which("growisofs") is None:
            raise RuntimeError("Утилита growisofs не установлена в системе")
        cmd = ["growisofs", "-dvd-compat", "-Z", f"{device}={iso_path}"]
        if speed:
            cmd.extend([f"-speed={speed}"])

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

                if use_wodim:
                    m = re.search(r"(\d+)\s+of\s+(\d+)\s+MB\s+written", clean)
                    if m:
                        written, total = int(m.group(1)), int(m.group(2))
                        if total > 0:
                            pct = (written / total) * 100
                            task_manager.update_progress(
                                task.id, pct, f"Запись CD: {written} из {total} МБ ({pct:.1f}%)"
                            )
                else:
                    m = re.search(r"\(\s*([\d.]+)%\)", clean)
                    if m:
                        pct = float(m.group(1))
                        task_manager.update_progress(task.id, pct, f"Запись DVD/BD: {pct:.1f}%")

        await proc.wait()
        if proc.returncode != 0:
            detail = " | ".join(last_lines[-3:]) if last_lines else f"Код возврата {proc.returncode}"
            raise RuntimeError(f"Ошибка записи: {detail}")

        if not use_wodim and eject_after:
            await drive_manager.eject(device)

    except asyncio.CancelledError:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()
        raise
