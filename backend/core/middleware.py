from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

from backend.modules.auth.dependencies import get_current_user_optional

PUBLIC_PREFIXES = ("/styles/", "/scripts/", "/locales/", "/img/")
PUBLIC_PATHS = {"/login", "/api/auth/login", "/api/auth/register", "/api/health", "/favicon.ico"}

async def auth_middleware(request: Request, call_next):
    path = request.url.path
    user = get_current_user_optional(request)
    request.state.user = user

    if path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES):
        return await call_next(request)

    if not user:
        if path.startswith("/api/"):
            return JSONResponse(status_code=401, content={"detail": "Требуется авторизация"})
        return RedirectResponse(url="/login", status_code=302)

    return await call_next(request)
