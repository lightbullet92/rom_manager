from typing import Optional
import markdown
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from backend.core.config import BASE_DIR, FRONTEND_DIR, IMG_DIR, load_auth_settings
from backend.core.i18n import render_localized_page

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(directory=FRONTEND_DIR / "pages")


def _resolve_active_lang(request: Request, lang: Optional[str]) -> str:
    """Определяет активный язык интерфейса из query-параметра, cookie или Accept-Language."""
    candidate = (lang or request.cookies.get("lang") or "").strip().lower()
    if not candidate:
        accept = request.headers.get("accept-language", "").lower()
        candidate = "en" if accept.startswith("en") else "ru"
    return "en" if candidate.startswith("en") else "ru"


def _render_md_file(base_name: str, active_lang: str) -> str:
    """Ищет локализованный файл <base_name>.<lang>.md, при отсутствии — <base_name>.md."""
    candidates = []
    if active_lang and active_lang != "ru":
        candidates.append(BASE_DIR / f"{base_name}.{active_lang}.md")
    candidates.append(BASE_DIR / f"{base_name}.md")

    for md_path in candidates:
        if md_path.exists():
            return markdown.markdown(
                md_path.read_text(encoding="utf-8"),
                extensions=["fenced_code", "tables", "nl2br"],
            )
    return ""


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    logo_path = IMG_DIR / "Logo.png"
    if logo_path.exists():
        return FileResponse(logo_path, media_type="image/png")
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, lang: Optional[str] = None):
    if getattr(request.state, "user", None):
        return RedirectResponse(url="/", status_code=302)
    cfg = load_auth_settings()
    return render_localized_page(
        templates,
        request,
        "bundled/login.html",
        "login",
        lang,
        extra_context={
            "allow_registration": bool(cfg.get("allow_local_registration", True)),
            "domain_enabled": bool(cfg.get("domain", {}).get("enabled", False)),
        },
    )


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, lang: Optional[str] = None):
    user = getattr(request.state, "user", None) or {}
    active_lang = _resolve_active_lang(request, lang)

    instructions_html = _render_md_file("INSTRUCTIONS", active_lang)

    readme_html = ""
    arch_html = ""
    if user.get("role") == "admin":
        readme_html = _render_md_file("README", active_lang)
        arch_html = _render_md_file("ARCHITECTURE", active_lang)

    return render_localized_page(
        templates,
        request,
        "bundled/index.html",
        "drives",
        lang,
        extra_context={
            "instructions_html": instructions_html,
            "readme_html": readme_html,
            "arch_html": arch_html,
        },
    )


@router.get("/images", response_class=HTMLResponse)
async def images_page(request: Request, lang: Optional[str] = None):
    return render_localized_page(templates, request, "bundled/images.html", "images", lang)


@router.get("/storage", response_class=HTMLResponse)
async def storage_page(request: Request, lang: Optional[str] = None):
    return render_localized_page(templates, request, "bundled/storage.html", "storage", lang)


@router.get("/tasks", response_class=HTMLResponse)
async def tasks_page(request: Request, lang: Optional[str] = None):
    return render_localized_page(templates, request, "bundled/tasks.html", "tasks", lang)


@router.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request, lang: Optional[str] = None):
    user = getattr(request.state, "user", None)
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/", status_code=302)
    return render_localized_page(templates, request, "bundled/settings.html", "settings", lang)
