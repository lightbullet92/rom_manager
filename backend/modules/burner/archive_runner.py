import asyncio
import re
import shutil

from backend.core.task_queue import TaskItem, task_manager

async def run_7z_command(
    task: TaskItem,
    cmd: list[str],
    stage_label: str,
    max_progress: float = 100.0,
) -> None:
    """Запускает процесс 7z, отслеживает проценты выполнения и поддерживает отмену."""
    if shutil.which("7z") is None:
        raise RuntimeError("Утилита 7z не установлена (sudo apt install p7zip-full)")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )

    buffer = ""
    last_lines: list[str] = []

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

                m = re.search(r"(\d+)%", clean)
                if m:
                    pct = float(m.group(1))
                    scaled = (pct / 100.0) * max_progress
                    task_manager.update_progress(task.id, scaled, f"{stage_label}: {pct:.0f}%")

        await proc.wait()
        if proc.returncode != 0:
            detail = " | ".join(last_lines[-3:]) if last_lines else f"Код возврата {proc.returncode}"
            raise RuntimeError(f"Ошибка 7z: {detail}")

    except asyncio.CancelledError:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()
        raise
