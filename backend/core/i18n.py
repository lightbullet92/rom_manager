import json
from typing import Optional
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from backend.core.config import LOCALES_DIR

DEFAULT_LANG = "ru"


def get_supported_langs() -> set[str]:
    """Автоматически определяет доступные языки по подпапкам в frontend/locales/."""
    if not LOCALES_DIR.exists():
        return {DEFAULT_LANG}
    langs = {p.name for p in LOCALES_DIR.iterdir() if p.is_dir()}
    return langs or {DEFAULT_LANG}


def resolve_lang(request: Request, lang: Optional[str] = None) -> str:
    """Определяет актуальный язык: query-параметр -> cookie -> язык по умолчанию."""
    supported = get_supported_langs()
    if lang in supported:
        return lang
    cookie_lang = request.cookies.get("lang")
    if cookie_lang in supported:
        return cookie_lang
    return DEFAULT_LANG


def _read_lang_dir(lang: str) -> dict:
    """Читает и объединяет все *.json файлы из папки frontend/locales/{lang}/."""
    merged: dict = {}
    lang_dir = LOCALES_DIR / lang
    if not lang_dir.is_dir():
        return merged

    for json_file in sorted(lang_dir.glob("*.json")):
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                merged.update(data)
    return merged


def load_locale(lang: str) -> dict:
    """Загружает базовый язык и накладывает поверх него переводы выбранного языка."""
    translations = _read_lang_dir(DEFAULT_LANG)
    if lang != DEFAULT_LANG:
        translations.update(_read_lang_dir(lang))
    return translations


def render_localized_page(
    templates: Jinja2Templates,
    request: Request,
    template_name: str,
    active_page: str,
    lang: Optional[str] = None,
    extra_context: Optional[dict] = None,
) -> HTMLResponse:
    """Рендерит HTML-шаблон с подставленными переводами, текущим пользователем и cookie языка."""
    supported = get_supported_langs()
    current_lang = resolve_lang(request, lang)
    translations = load_locale(current_lang)

    context = {
        "t": translations,
        "lang": current_lang,
        "active_page": active_page,
        "user": getattr(request.state, "user", None),
    }
    if extra_context:
        context.update(extra_context)

    response = templates.TemplateResponse(
        request=request,
        name=template_name,
        context=context,
    )
    if lang in supported:
        response.set_cookie(key="lang", value=current_lang, max_age=60 * 60 * 24 * 30)
    return response
