import asyncio
import hashlib
from pathlib import Path
from typing import Optional

from backend.core.task_queue import TaskItem, task_manager

CHUNK_SIZE = 4 * 1024 * 1024  # 4 МБ на итерацию


def _read_chunk(f, size: int) -> bytes:
    return f.read(size)


async def checksum_worker(
    task: TaskItem,
    source_path: Path,
    total_bytes: int,
    expected_hash: Optional[str] = None,
):
    """Фоновый расчёт SHA256 и MD5 для файла или блочного устройства (/dev/sr*) с прогрессом."""
    sha256_ctx = hashlib.sha256()
    md5_ctx = hashlib.md5()
    processed = 0
    last_reported_pct = -1.0

    with open(source_path, "rb") as f:
        while True:
            if task.status == "cancelled":
                raise asyncio.CancelledError()

            chunk = await asyncio.to_thread(_read_chunk, f, CHUNK_SIZE)
            if not chunk:
                break

            sha256_ctx.update(chunk)
            md5_ctx.update(chunk)
            processed += len(chunk)

            if total_bytes > 0:
                pct = min(99.9, (processed / total_bytes) * 100.0)
                if pct - last_reported_pct >= 0.5:
                    last_reported_pct = pct
                    mb_done = processed / (1024 * 1024)
                    task_manager.update_progress(
                        task.id, pct, f"Расчёт хешей: {pct:.1f}% ({mb_done:.1f} МБ)"
                    )

    sha256_hex = sha256_ctx.hexdigest()
    md5_hex = md5_ctx.hexdigest()

    result_text = f"SHA256: {sha256_hex} | MD5: {md5_hex}"

    if expected_hash and expected_hash.strip():
        clean_expected = expected_hash.strip().lower()
        if clean_expected in (sha256_hex, md5_hex):
            result_text = f"✅ СОВПАДАЕТ | {result_text}"
        else:
            raise RuntimeError(f"❌ НЕ СОВПАДАЕТ (ожидалось: {clean_expected}) | {result_text}")

    task.message = result_text
