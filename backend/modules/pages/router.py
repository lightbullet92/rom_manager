from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
import markdown

from backend.core.config import BASE_DIR
from backend.core.i18n import detect_language, render_page
from backend.modules.auth.dependencies import require_admin

router = APIRouter(tags=["Web Pages"])

def _load_doc_html(base_name: str, lang: str) -> str:
    filename = f"{base_name}.en.md" if lang == "en" else f"{base_name}.md"
    md_path = BASE_DIR / filename
    if not md_path.exists():
        md_path = BASE_DIR / f"{base_name}.md"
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
            "instructions_html": _load_doc_html("INSTRUCTIONS", lang),
            "readme_html": _load_doc_html("README", lang),
            "architecture_html": _load_doc_html("ARCHITECTURE", lang),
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
