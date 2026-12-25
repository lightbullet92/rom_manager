import asyncio
import os
from pathlib import Path
from typing import List

from backend.core.task_models import TaskItem
from backend.modules.burner.merge_validator import parse_and_validate_volumes

def _is_task_cancelled(task: TaskItem) -> bool:
    return bool(getattr(task, "cancelled", False) or getattr(task, "is_cancelled", False))

def _sync_merge_files(sorted_volumes: List[Path], out_path: Path, task: TaskItem, max_pct: int) -> None:
    total_bytes = sum(v.stat().st_size for v in sorted_volumes)
    if total_bytes <= 0:
        raise RuntimeError("Суммарный размер выбранных томов равен 0 байт")

    written = 0
    chunk_size = 4 * 1024 * 1024

    with open(out_path, "wb") as dst:
        for idx, vol in enumerate(sorted_volumes, start=1):
            task.message = f"Склейка тома {idx}/{len(sorted_volumes)}: {vol.name}..."
            with open(vol, "rb") as src:
                while True:
                    if _is_task_cancelled(task):
                        raise InterruptedError("Задача отменена пользователем")
                    buf = src.read(chunk_size)
                    if not buf:
                        break
                    dst.write(buf)
                    written += len(buf)
                    task.progress = min(max_pct, int((written / total_bytes) * max_pct))

async def _extract_with_7z(task: TaskItem, archive_path: Path, dest_dir: Path, start_pct: int, end_pct: int) -> None:
    proc = await asyncio.create_subprocess_exec(
        "7z", "x", "-y", f"-o{dest_dir}", str(archive_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    task.process = proc
    task.progress = start_pct

    while proc.returncode is None:
        if _is_task_cancelled(task):
            proc.terminate()
            await proc.wait()
            raise InterruptedError("Распаковка отменена пользователем")
        await asyncio.sleep(0.4)
        if task.progress < end_pct - 2:
            task.progress += 1

    out, _ = await proc.communicate()
    if proc.returncode != 0:
        err_text = out.decode("utf-8", errors="replace").strip()[-300:]
        raise RuntimeError(f"Ошибка распаковки 7z (код {proc.returncode}): {err_text}")

async def worker_merge_volumes(
    task: TaskItem,
    volume_paths: List[Path],
    output_path: Path,
    extract_after: bool = False,
) -> None:
    try:
        _, sorted_volumes = parse_and_validate_volumes(volume_paths)
        merge_target_pct = 65 if extract_after else 98

        await asyncio.to_thread(_sync_merge_files, sorted_volumes, output_path, task, merge_target_pct)

        if extract_after:
            extract_dir = output_path.parent / output_path.stem
            extract_dir.mkdir(parents=True, exist_ok=True)
            task.message = f"Распаковка объединённого архива в {extract_dir.name}/..."
            await _extract_with_7z(task, output_path, extract_dir, start_pct=65, end_pct=98)

        task.progress = 100
        task.message = f"Тома успешно объединены в {output_path.name}"
    except Exception:
        if output_path.exists():
            try:
                os.remove(output_path)
            except OSError:
                pass
        raise
