from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.services.auth import is_admin_authenticated


def require_admin_api(request: Request) -> JSONResponse | None:
    if not is_admin_authenticated(request):
        return JSONResponse({"ok": False, "message": "Unauthorized."}, status_code=401)
    return None


def require_admin_page(request: Request) -> RedirectResponse | None:
    if not is_admin_authenticated(request):
        next_path = request.url.path
        return RedirectResponse(url=f"/admin/login?next={next_path}", status_code=302)
    return None
