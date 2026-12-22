import shutil
import tempfile
from pathlib import Path
from typing import List

from backend.core.config import TEMP_BUILD_DIR
from backend.core.task_queue import TaskItem
from backend.modules.burner.iso_runner import run_genisoimage

async def create_iso_worker(
    task: TaskItem,
    source_dir: Path,
    target_iso: Path,
    volume_label: str = "ROM_ARCHIVE",
    cleanup_source: bool = False,
) -> None:
    """Упаковывает указанную директорию в ISO-образ."""
    try:
        await run_genisoimage(task, source_dir, target_iso, volume_label)
    finally:
        if cleanup_source and source_dir.exists():
            shutil.rmtree(source_dir, ignore_errors=True)

async def create_iso_from_selection_worker(
    task: TaskItem,
    selected_paths: List[Path],
    target_iso: Path,
    volume_label: str = "ROM_SELECTION",
) -> None:
    """Копирует выбранные файлы и папки во временную директорию и собирает единый ISO-образ."""
    TEMP_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(tempfile.mkdtemp(dir=TEMP_BUILD_DIR))

    try:
        total = max(len(selected_paths), 1)
        for idx, item in enumerate(selected_paths, start=1):
            dest = staging_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
            pct = (idx / total) * 20.0
            task_manager_msg = f"Копирование объектов ({idx}/{total}): {item.name}"
            from backend.core.task_queue import task_manager
            task_manager.update_progress(task.id, pct, task_manager_msg)

        await run_genisoimage(task, staging_dir, target_iso, volume_label)
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
