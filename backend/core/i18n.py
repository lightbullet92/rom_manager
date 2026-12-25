import json
from pathlib import Path
from typing import Any, Dict, Optional
import markdown
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from backend.core.config import DATA_DIR, FRONTEND_DIR, IMG_DIR, SETTINGS_DIR

LOCALES_DIR = FRONTEND_DIR / "locales"
PAGES_DIR = FRONTEND_DIR / "pages"
CONTENT_PAGES_DIR = DATA_DIR / "content" / "pages"

templates = Jinja2Templates(directory=str(PAGES_DIR))

def _get_branding_context() -> Dict[str, Any]:
    app_title = "ROM Manager"
    settings_file = SETTINGS_DIR / "settings.json"
    if settings_file.exists():
        try:
            data = json.loads(settings_file.read_text(encoding="utf-8"))
            custom_title = str(data.get("app_title") or "").strip()
            if custom_title:
                app_title = custom_title
        except (json.JSONDecodeError, OSError):
            pass

    logo_file = IMG_DIR / "Logo.png"
    logo_v = int(logo_file.stat().st_mtime) if logo_file.exists() else 1
    return {
        "app_title": app_title,
        "logo_url": f"/img/Logo.png?v={logo_v}",
    }

def detect_language(request: Request) -> str:
    query_lang = (request.query_params.get("lang") or "").strip().lower()
    if query_lang in ("ru", "en"):
        return query_lang
    cookie_lang = (request.cookies.get("rom_lang") or "").strip().lower()
    if cookie_lang in ("ru", "en"):
        return cookie_lang
    accept = (request.headers.get("accept-language") or "").lower()
    if accept.startswith("en"):
        return "en"
    return "ru"

def detect_theme(request: Request) -> str:
    cookie_theme = (request.cookies.get("rom_theme") or "").strip().lower()
    return cookie_theme if cookie_theme in ("light", "dark") else "dark"

def load_translations(lang: str) -> Dict[str, str]:
    lang_code = lang if lang in ("ru", "en") else "ru"
    merged: Dict[str, str] = {}
    for search_lang in ("ru", lang_code) if lang_code != "ru" else ("ru",):
        lang_dir = LOCALES_DIR / search_lang
        if lang_dir.exists() and lang_dir.is_dir():
            for jf in sorted(lang_dir.glob("*.json"), key=lambda p: p.name.lower()):
                try:
                    data = json.loads(jf.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        merged.update(data)
                except (json.JSONDecodeError, OSError):
                    continue
    return merged

def load_page_markdown(page_name: str, lang: str) -> str:
    """Ищет data/content/pages/<lang>/<page_name>.md строго для текущего языка."""
    lang_code = lang if lang in ("ru", "en") else "ru"
    clean_stem = Path(page_name).stem
    md_file = CONTENT_PAGES_DIR / lang_code / f"{clean_stem}.md"
    if not md_file.exists() or not md_file.is_file():
        return ""

    raw_md = md_file.read_text(encoding="utf-8").strip()
    if not raw_md:
        return ""
    return markdown.markdown(
        raw_md,
        extensions=["fenced_code", "tables", "nl2br"],
    )

def render_page(
    request: Request,
    template_name: str,
    context: Optional[Dict[str, Any]] = None,
    status_code: int = 200,
) -> HTMLResponse:
    lang = detect_language(request)
    theme = detect_theme(request)
    translations = load_translations(lang)
    page_stem = Path(template_name).stem
    branding = _get_branding_context()

    ctx: Dict[str, Any] = {
        "request": request,
        "lang": lang,
        "theme": theme,
        "t": translations,
        "user": getattr(request.state, "user", None),
        "page_md_html": load_page_markdown(page_stem, lang),
        **branding,
    }
    if context:
        ctx.update(context)

    response = templates.TemplateResponse(
        request=request,
        name=template_name,
        context=ctx,
        status_code=status_code,
    )

    query_lang = (request.query_params.get("lang") or "").strip().lower()
    if query_lang in ("ru", "en"):
        response.set_cookie(
            key="rom_lang",
            value=query_lang,
            max_age=365 * 24 * 3600,
            path="/",
            samesite="lax",
        )

    return response
