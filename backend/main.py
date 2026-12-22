from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.core.config import (
    FRONTEND_DIR,
    IMG_DIR,
    LOCALES_DIR,
    ensure_project_dirs,
    load_auth_settings,
    load_main_settings,
)
from backend.core.database import init_db
from backend.core.drives_watcher import drives_watcher
from backend.core.middleware import auth_middleware
from backend.modules.admin.router import router as admin_router
from backend.modules.auth.router import router as auth_router
from backend.modules.burner.router import router as burner_router
from backend.modules.drives.router import router as drives_router
from backend.modules.files.router import router as files_router
from backend.modules.pages.router import router as pages_router
from backend.modules.storage.mount_manager import MountManager
from backend.modules.storage.router import router as storage_router
from backend.modules.tasks.router import router as tasks_router
from backend.modules.ws.router import router as ws_router

mount_manager = MountManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_project_dirs()
    init_db()
    load_auth_settings()
    await mount_manager.mount_all_auto()
    drives_watcher.start()
    yield
    await drives_watcher.stop()

main_cfg = load_main_settings()
app = FastAPI(title=main_cfg.get("app_name", "ROM Manager"), lifespan=lifespan)

ensure_project_dirs()

app.mount("/styles", StaticFiles(directory=FRONTEND_DIR / "styles"), name="styles")
app.mount("/scripts", StaticFiles(directory=FRONTEND_DIR / "scripts"), name="scripts")
app.mount("/locales", StaticFiles(directory=LOCALES_DIR), name="locales")
app.mount("/img", StaticFiles(directory=IMG_DIR), name="img")

app.middleware("http")(auth_middleware)

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(drives_router)
app.include_router(files_router)
app.include_router(tasks_router)
app.include_router(burner_router)
app.include_router(storage_router)
app.include_router(ws_router)
app.include_router(pages_router)

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
