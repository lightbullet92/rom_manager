from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
import markdown

from backend.core.config import BASE_DIR
from backend.core.i18n import detect_language, render_page
from backend.modules.auth.dependencies import require_admin

router = APIRouter(tags=["Web Pages"])

def _load_instructions_html(lang: str) -> str:
    filename = "INSTRUCTIONS.en.md" if lang == "en" else "INSTRUCTIONS.md"
    md_path = BASE_DIR / filename
    if not md_path.exists():
        md_path = BASE_DIR / "INSTRUCTIONS.md"
    if not md_path.exists():
        return ""
    raw = md_path.read_text(encoding="utf-8")
    return markdown.markdown(raw, extensions=["fenced_code", "tables", "nl2br"])

@router.get("/", response_class=HTMLResponse)
async def page_drives(request: Request):
    lang = detect_language(request)
    return render_page(
        request,
        "bundled/index.html",
        {
            "active_page": "drives",
            "instructions_html": _load_instructions_html(lang),
        },
    )

@router.get("/images", response_class=HTMLResponse)
async def page_images(request: Request):
    return render_page(request, "bundled/images.html", {"active_page": "images"})

@router.get("/storage", response_class=HTMLResponse)
async def page_storage(request: Request):
    return render_page(request, "bundled/storage.html", {"active_page": "storage"})

@router.get("/tasks", response_class=HTMLResponse)
async def page_tasks(request: Request):
    return render_page(request, "bundled/tasks.html", {"active_page": "tasks"})

@router.get("/settings", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def page_settings(request: Request):
    return render_page(request, "bundled/settings.html", {"active_page": "settings"})

@router.get("/system", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def page_system(request: Request):
    return render_page(request, "bundled/system.html", {"active_page": "system"})

@router.get("/login", response_class=HTMLResponse)
async def page_login(request: Request):
    if getattr(request.state, "user", None):
        return RedirectResponse(url="/", status_code=302)
    return render_page(request, "bundled/login.html", {"active_page": "login"})
