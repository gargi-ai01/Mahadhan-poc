"""Invoice files. Admin-only: they contain farmers' purchase details."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import get_settings, require_admin_api
from app.core.config import Settings
from app.services import storage

router = APIRouter(tags=["uploads"], dependencies=[Depends(require_admin_api)])


@router.get(
    f"{storage.UPLOADS_ROUTE}/{{stored_name}}",
    response_class=FileResponse,
    response_model=None,  # binary file, no JSON model
)
def get_upload(stored_name: str, settings: Settings = Depends(get_settings)) -> FileResponse:
    """Stream one stored invoice file to a signed-in admin."""
    path, mime = storage.resolve_upload(stored_name, settings=settings)
    return FileResponse(
        path,
        media_type=mime,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )
