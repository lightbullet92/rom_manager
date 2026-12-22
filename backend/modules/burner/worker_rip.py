import asyncio
import os
import re
import shutil
from pathlib import Path
from backend.core.task_queue import TaskItem, task_manager

async def rip_disc_worker(task: TaskItem, device: str, target_path: Path, total_bytes: int):
    """Фоновая задача снятия образа с диска через ddrescue или dd."""
    use_ddrescue = shutil.which("ddrescue") is not None

    if use_ddrescue:
        cmd = ["ddrescue", "-b", "2048", "-n", device, str(target_path)]
    else:
        cmd = ["dd", f"if={device}", f"of={target_path}", "bs=2048", "status=progress"]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stream = proc.stdout if use_ddrescue else proc.stderr
    buffer = ""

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
                if use_ddrescue:
                    m = re.search(r"pct rescued:\s*([\d.]+)%", line)
                    if m:
                        pct = float(m.group(1))
                        task_manager.update_progress(task.id, pct, f"Чтение диска: {pct:.1f}%")
                else:
                    m = re.search(r"^(\d+)\s+bytes", line.strip())
                    if m and total_bytes > 0:
                        copied = int(m.group(1))
                        pct = (copied / total_bytes) * 100
                        mb_copied = copied / (1024 * 1024)
                        task_manager.update_progress(task.id, pct, f"Скопировано: {mb_copied:.1f} МБ")

        await proc.wait()
        if proc.returncode != 0:
            err_out = (await proc.stderr.read()).decode("utf-8", errors="replace").strip() if proc.stderr else ""
            raise RuntimeError(err_out or f"Процесс завершился с кодом {proc.returncode}")

    except asyncio.CancelledError:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()
        if target_path.exists():
            os.remove(target_path)
        raise
    except Exception:
        if target_path.exists():
            os.remove(target_path)
        raise
