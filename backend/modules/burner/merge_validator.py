import re
from pathlib import Path
from typing import List, Tuple

VOLUME_SUFFIX_RE = re.compile(r"^(.+\.(?:7z|zip|tar|rar|iso))\.(\d{3,4})$", re.IGNORECASE)

def parse_and_validate_volumes(volume_paths: List[Path]) -> Tuple[str, List[Path]]:
    """Проверяет, что все файлы — последовательные тома одного архива (.001, .002, ...)."""
    if len(volume_paths) < 2:
        raise ValueError("Выберите минимум два тома архива для склейки")

    parsed: List[Tuple[int, Path]] = []
    base_names = set()

    for p in volume_paths:
        if not p.exists() or not p.is_file():
            raise ValueError(f"Файл тома не найден: {p.name}")

        m = VOLUME_SUFFIX_RE.match(p.name)
        if not m:
            raise ValueError(f"Файл '{p.name}' не является номерным томом архива (ожидается .001, .002...)")

        base_names.add(m.group(1))
        parsed.append((int(m.group(2)), p))

    if len(base_names) > 1:
        raise ValueError("Выбранные тома принадлежат разным архивам")

    parsed.sort(key=lambda item: item[0])
    numbers = [num for num, _ in parsed]

    if numbers[0] != 1:
        raise ValueError(f"Склейка должна начинаться с первого тома (.001), а не с .{numbers[0]:03d}")

    expected = list(range(1, len(numbers) + 1))
    if numbers != expected:
        missing = set(expected) - set(numbers)
        missing_str = ", ".join(f".{n:03d}" for n in sorted(missing))
        raise ValueError(f"Обнаружен пропуск томов архива: отсутствуют {missing_str}")

    return next(iter(base_names)), [p for _, p in parsed]
