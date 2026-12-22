import asyncio
import shutil
import sqlite3
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import httpx
from backend.core.config import DATA_DIR, FILES_DIR, MOUNTS_DIR, ensure_project_dirs
from backend.core.database import init_db
from backend.main import app

DB_FILE = DATA_DIR / "db" / "rom_manager.db"
TEST_USER_A = "smoke_user_a"
TEST_USER_B = "smoke_user_b"
TEST_PASS = "TestPass123!"

def _cleanup_test_data() -> None:
    if DB_FILE.exists():
        with sqlite3.connect(DB_FILE) as conn:
            tables = [
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            ]
            for tbl in tables:
                cols = [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
                if "username" in cols:
                    conn.execute(f"DELETE FROM {tbl} WHERE username IN (?, ?)", (TEST_USER_A, TEST_USER_B))
            conn.commit()

    for u in (TEST_USER_A, TEST_USER_B):
        shutil.rmtree(FILES_DIR / u, ignore_errors=True)
        shutil.rmtree(MOUNTS_DIR / u, ignore_errors=True)

async def _wait_task(client: httpx.AsyncClient, task_id: str, timeout: float = 25.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = await client.get("/api/tasks")
        assert res.status_code == 200, f"Ошибка /api/tasks: {res.text}"
        for t in res.json().get("tasks", []):
            if t["id"] == task_id and t["status"] in ("completed", "failed", "cancelled"):
                return t
        await asyncio.sleep(0.25)
    raise TimeoutError(f"Задача {task_id} не завершилась за {timeout} сек.")

async def run_smoke_tests() -> None:
    print("=== Быстрый функциональный тест ROM Manager ===")
    ensure_project_dirs()
    init_db()
    _cleanup_test_data()

    transport = httpx.ASGITransport(app=app)
    try:
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as client_a,
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as client_b,
        ):
            # 1. Регистрация и вход двух пользователей
            r = await client_a.post("/api/auth/register", json={"username": TEST_USER_A, "password": TEST_PASS})
            assert r.status_code == 200, f"Регистрация A: {r.text}"
            r = await client_b.post("/api/auth/register", json={"username": TEST_USER_B, "password": TEST_PASS})
            assert r.status_code == 200, f"Регистрация B: {r.text}"
            print("[OK] 1. Локальная регистрация и сессии пользователей")

            # 2. Создание папки и загрузка файла пользователем A
            r = await client_a.post("/api/storage/mkdir", json={"path": f"files/{TEST_USER_A}/docs_folder"})
            assert r.status_code == 200, f"mkdir: {r.text}"

            sample_bytes = "Тестовый документ с кириллицей для проверки ISO и SHA256\n".encode("utf-8") * 500
            r = await client_a.post(
                "/api/storage/upload",
                data={"path": f"files/{TEST_USER_A}/docs_folder"},
                files=[("files", ("Документ_Тест_2026.txt", sample_bytes, "text/plain"))],
            )
            assert r.status_code == 200, f"upload: {r.text}"
            print("[OK] 2. Создание директории и загрузка файла с кириллицей")

            # 3. Проверка изоляции: пользователь B не должен видеть файлы пользователя A
            r = await client_b.get(f"/api/storage/browse?path=files/{TEST_USER_A}")
            assert r.status_code == 403, f"Нарушена изоляция папок! Статус: {r.status_code}"
            print("[OK] 3. Проверка изоляции директорий между пользователями (HTTP 403)")

            # 4. Сборка ISO из папки проводника (genisoimage)
            r = await client_a.post(
                "/api/burner/create-iso/folder",
                json={
                    "source_dir": f"files/{TEST_USER_A}/docs_folder",
                    "iso_name": "test_folder_build.iso",
                    "volume_label": "TEST_ISO",
                },
            )
            assert r.status_code == 200, f"create-iso/folder: {r.text}"
            task = await _wait_task(client_a, r.json()["task"]["id"])
            assert task["status"] == "completed", f"Ошибка сборки ISO: {task}"
            assert (FILES_DIR / TEST_USER_A / "test_folder_build.iso").exists()
            print("[OK] 4. Сборка ISO-образа из папки через genisoimage")

            # 5. Расчёт SHA256 и MD5 собранного ISO
            r = await client_a.post(
                "/api/burner/checksum",
                json={"target_type": "file", "target": f"files/{TEST_USER_A}/test_folder_build.iso"},
            )
            assert r.status_code == 200, f"checksum: {r.text}"
            task = await _wait_task(client_a, r.json()["task"]["id"])
            assert task["status"] == "completed" and "SHA256" in task["message"], f"Ошибка хеша: {task}"
            print("[OK] 5. Расчёт контрольных сумм SHA256 / MD5")

            # 6. Многотомная архивация с упаковкой тома в ISO (7z + genisoimage)
            r = await client_a.post(
                "/api/burner/archive",
                json={
                    "source_path": f"files/{TEST_USER_A}/docs_folder",
                    "archive_name": "test_pack.7z",
                    "archive_format": "7z",
                    "compression_level": 1,
                    "split_size_mb": 10,
                    "pack_volumes_to_iso": True,
                },
            )
            assert r.status_code == 200, f"archive: {r.text}"
            task = await _wait_task(client_a, r.json()["task"]["id"])
            assert task["status"] == "completed", f"Ошибка архивации в ISO: {task}"
            assert (FILES_DIR / TEST_USER_A / "test_pack.7z.001.iso").exists()
            print("[OK] 6. Многотомная архивация (7z) с упаковкой томов в ISO")

            # 7. Проверка списка приводов и очистки истории задач
            r = await client_a.get("/api/drives")
            assert r.status_code == 200, f"drives: {r.text}"

            clear_ok = False
            for method, url in (
                ("POST", "/api/tasks/clear"),
                ("POST", "/api/tasks/clear-finished"),
                ("DELETE", "/api/tasks/clear"),
                ("DELETE", "/api/tasks"),
            ):
                resp = await client_a.request(method, url)
                if resp.status_code == 200:
                    clear_ok = True
                    break
            assert clear_ok, "Не удалось очистить историю задач ни по одному из эндпоинтов /api/tasks*"
            print("[OK] 7. Опрос приводов (/api/drives) и очистка истории задач")

        print("\n=== ВСЕ 7 СЦЕНАРИЕВ УСПЕШНО ПРОЙДЕНЫ ===")
    finally:
        _cleanup_test_data()

if __name__ == "__main__":
    asyncio.run(run_smoke_tests())
