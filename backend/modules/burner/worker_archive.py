import re
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from backend.core.config import TEMP_BUILD_DIR
from backend.core.task_queue import TaskItem
from backend.modules.burner.archive_iso_packer import pack_volumes_to_iso_files
from backend.modules.burner.archive_runner import run_7z_command


async def archive_and_split_worker(
    task: TaskItem,
    source_path: Path,
    output_dir: Path,
    archive_name: str,
    archive_format: str,
    compression_level: int,
    split_size_mb: Optional[int],
    pack_volumes_to_iso: bool,
    iso_output_dir: Optional[Path] = None,
):
    """Фоновая задача архивации и многотомного разбиения через 7z (+ упаковка томов в ISO)."""
    clean_base = re.sub(r"[^\w.\-() ]", "_", Path(archive_name).name.strip())
    ext = f".{archive_format}"
    if not clean_base.lower().endswith(ext):
        clean_base += ext

    TEMP_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(dir=TEMP_BUILD_DIR)) if pack_volumes_to_iso else output_dir
    target_archive = work_dir / clean_base

    cmd = [
        "7z", "a",
        f"-t{archive_format}",
        f"-mx={compression_level}",
        "-bsp1",
        "-y",
    ]
    if split_size_mb and split_size_mb > 0:
        cmd.append(f"-v{split_size_mb}m")

    cmd.extend([str(target_archive), str(source_path)])

    try:
        max_pct = 75.0 if pack_volumes_to_iso else 100.0
        await run_7z_command(task, cmd, stage_label="Архивация", max_progress=max_pct)

        if pack_volumes_to_iso:
            await pack_volumes_to_iso_files(
                task,
                work_dir,
                clean_base,
                start_progress=75.0,
                iso_output_dir=iso_output_dir,
            )
    finally:
        if pack_volumes_to_iso and work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


async def extract_archive_worker(
    task: TaskItem,
    archive_path: Path,
    dest_dir: Path,
):
    """Фоновая задача распаковки архива (включая многотомные .001) через 7z."""
    dest_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "7z", "x",
        str(archive_path),
        f"-o{dest_dir}",
        "-bsp1",
        "-y",
    ]
    await run_7z_command(task, cmd, stage_label="Распаковка", max_progress=100.0)
