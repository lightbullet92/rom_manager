import asyncio
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from backend.core.config import BASE_DIR, SETTINGS_DIR

VERSION_FILE = BASE_DIR / "VERSION"
PROTECTED_TOP_NAMES = {
    ".git",
    ".venv",
    "venv",
    "data",
    "__pycache__",
    ".vscode",
    ".idea",
}

def read_app_version() -> str:
    if VERSION_FILE.exists():
        return VERSION_FILE.read_text(encoding="utf-8").strip() or "1.0.0"
    return "1.0.0"

async def _run_cmd(*args: str, cwd: Path = BASE_DIR) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    out, _ = await proc.communicate()
    code = proc.returncode if proc.returncode is not None else -1
    return code, out.decode("utf-8", errors="replace").strip()

async def get_git_update_status(fetch_remote: bool = False) -> Dict[str, Any]:
    """Проверяет текущую версию, состояние Git-репозитория и наличие новых коммитов."""
    info: Dict[str, Any] = {
        "version": read_app_version(),
        "is_git": (BASE_DIR / ".git").exists(),
        "branch": "",
        "commit": "",
        "commit_date": "",
        "remote_url": "",
        "updates_available": 0,
        "changelog": [],
        "git_error": "",
    }
    if not info["is_git"] or shutil.which("git") is None:
        return info

    _, branch = await _run_cmd("git", "rev-parse", "--abbrev-ref", "HEAD")
    _, commit = await _run_cmd("git", "rev-parse", "--short", "HEAD")
    _, cdate = await _run_cmd("git", "log", "-1", "--format=%ci")
    _, remote = await _run_cmd("git", "remote", "get-url", "origin")

    info["branch"] = branch if branch != "HEAD" else "main"
    info["commit"] = commit
    info["commit_date"] = cdate[:19] if cdate else ""
    info["remote_url"] = remote

    if fetch_remote:
        code, out = await _run_cmd("git", "fetch", "origin", info["branch"])
        if code != 0:
            info["git_error"] = out or "Не удалось получить данные из удалённого репозитория"
            return info

        c_cnt, cnt_out = await _run_cmd("git", "rev-list", "--count", f"HEAD..origin/{info['branch']}")
        if c_cnt == 0 and cnt_out.isdigit():
            info["updates_available"] = int(cnt_out)

        if info["updates_available"] > 0:
            c_log, log_out = await _run_cmd(
                "git", "log", "--oneline", "-n", "10", f"HEAD..origin/{info['branch']}"
            )
            if c_log == 0 and log_out:
                info["changelog"] = [line.strip() for line in log_out.splitlines() if line.strip()]

    return info

async def _post_update_rebuild() -> None:
    """Обновляет зависимости (при необходимости) и пересобирает фронтенд и архитектуру."""
    req_file = BASE_DIR / "backend" / "requirements.txt"
    if req_file.exists():
        await _run_cmd(sys.executable, "-m", "pip", "install", "-q", "-r", str(req_file))

    build_script = BASE_DIR / "build_assets.py"
    if build_script.exists():
        await _run_cmd(sys.executable, str(build_script))

    arch_script = BASE_DIR / "gen_arch.py"
    if arch_script.exists():
        await _run_cmd(sys.executable, str(arch_script))

async def apply_git_update() -> Dict[str, Any]:
    """Выполняет обновление из origin с откатом к предыдущему коммиту при ошибке."""
    if not (BASE_DIR / ".git").exists():
        raise RuntimeError("Директория проекта не является Git-репозиторием")

    code_prev, prev_commit = await _run_cmd("git", "rev-parse", "HEAD")
    if code_prev != 0 or not prev_commit:
        raise RuntimeError("Не удалось определить текущий коммит (сделайте первый коммит в репозиторий)")

    _, branch = await _run_cmd("git", "rev-parse", "--abbrev-ref", "HEAD")
    target_branch = branch if branch and branch != "HEAD" else "main"

    code_fetch, out_fetch = await _run_cmd("git", "fetch", "origin", target_branch)
    if code_fetch != 0:
        raise RuntimeError(f"Ошибка git fetch: {out_fetch}")

    code_reset, out_reset = await _run_cmd("git", "reset", "--hard", f"origin/{target_branch}")
    if code_reset != 0:
        raise RuntimeError(f"Ошибка git reset: {out_reset}")

    try:
        await _post_update_rebuild()
    except Exception as exc:
        await _run_cmd("git", "reset", "--hard", prev_commit)
        await _post_update_rebuild()
        raise RuntimeError(f"Ошибка сборки после обновления (выполнен откат): {exc}")

    _, new_short = await _run_cmd("git", "rev-parse", "--short", "HEAD")
    return {"status": "updated", "version": read_app_version(), "commit": new_short}

def _safe_extract_tar(archive_path: Path, extract_dir: Path) -> None:
    """Безопасная распаковка tar.gz с проверкой на Path Traversal."""
    base_resolved = extract_dir.resolve()
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            dest = (extract_dir / member.name).resolve()
            if dest != base_resolved and base_resolved not in dest.parents:
                raise ValueError(f"Небезопасный путь в архиве: {member.name}")
        tf.extractall(path=extract_dir)

def _find_payload_root(extract_dir: Path) -> Path:
    """Определяет корень проекта внутри архива (учитывает вложенную папку GitHub Releases)."""
    items = [p for p in extract_dir.iterdir() if not p.name.startswith(".")]
    if len(items) == 1 and items[0].is_dir():
        candidate = items[0]
        if (candidate / "backend").exists() or (candidate / "init.py").exists():
            return candidate
    return extract_dir

def _copy_release_tree(src_root: Path, dst_root: Path) -> List[str]:
    """Копирует файлы релиза поверх проекта, не затрагивая data/, backend/settings/*.json, .git и .venv."""
    updated_items: List[str] = []
    for item in src_root.iterdir():
        if item.name in PROTECTED_TOP_NAMES:
            continue

        target = dst_root / item.name
        if item.is_dir():
            for sub_src in item.rglob("*"):
                rel = sub_src.relative_to(src_root)
                # Защищаем рабочие конфиги в backend/settings/
                if rel.parts[:2] == ("backend", "settings") and rel.name != ".gitkeep":
                    continue
                sub_dst = dst_root / rel
                if sub_src.is_dir():
                    sub_dst.mkdir(parents=True, exist_ok=True)
                else:
                    sub_dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sub_src, sub_dst)
            updated_items.append(item.name + "/")
        else:
            shutil.copy2(item, target)
            updated_items.append(item.name)

    return updated_items

async def apply_tar_release_update(archive_path: Path) -> Dict[str, Any]:
    """Распаковывает .tar.gz релиз, обновляет код и пересобирает фронтенд."""
    with tempfile.TemporaryDirectory(prefix="rom_upd_") as tmp_name:
        extract_dir = Path(tmp_name)
        await asyncio.to_thread(_safe_extract_tar, archive_path, extract_dir)
        payload_root = _find_payload_root(extract_dir)

        if not (payload_root / "backend").exists():
            raise ValueError("Архив не содержит директорию backend/ (неверный пакет обновления)")

        # Резервная копия рабочих JSON-конфигов
        backup_dir = extract_dir / "_settings_bak"
        backup_dir.mkdir(parents=True, exist_ok=True)
        for cfg in SETTINGS_DIR.glob("*.json"):
            shutil.copy2(cfg, backup_dir / cfg.name)

        await asyncio.to_thread(_copy_release_tree, payload_root, BASE_DIR)
        await _post_update_rebuild()

    return {"status": "updated", "version": read_app_version()}
