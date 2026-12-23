"""
Module: app.main
Purpose: Build the FastAPI application: lifespan, error mapping, static files, routers.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import admin, claims, health, otp, pages, uploads, whatsapp
from app.core.config import get_settings
from app.core.errors import AppError, LoginRequired
from app.seed import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(init_db)
    # Name the invoice reader so a stale GEMINI_MODEL in the shell shows up here.
    reader = f"gemini {settings.gemini_model}" if settings.gemini_api_key else "stub (no GEMINI_API_KEY)"
    logger.info("Startup complete (env=%s, invoice reader=%s)", settings.app_env, reader)
    yield
    logger.info("Shutdown complete")


def _error_body(message: str, code: str = "generic") -> dict[str, object]:
    return {"ok": False, "message": message, "code": code}


async def _app_error(_request: Request, exc: AppError) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error("%s: %s", type(exc).__name__, exc.detail or exc.message, exc_info=exc)
    elif exc.detail:
        logger.info("%s: %s", type(exc).__name__, exc.detail)
    return JSONResponse(_error_body(exc.message, exc.code), status_code=exc.status_code)


async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = sorted({str(error["loc"][-1]) for error in exc.errors() if error.get("loc")})
    hint = f" Check: {', '.join(fields)}." if fields else ""
    return JSONResponse(_error_body(f"Some details are missing or invalid.{hint}"), status_code=422)


async def _login_required(_request: Request, exc: LoginRequired) -> RedirectResponse:
    return RedirectResponse(url=f"/admin/login?next={quote(exc.next_path)}", status_code=302)


async def _unhandled(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error", exc_info=exc)
    return JSONResponse(_error_body("Something went wrong. Please try again."), status_code=500)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Mahadhan Invoice Rewards", version="1.0.0", lifespan=lifespan)
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(LoginRequired, _login_required)
    app.add_exception_handler(Exception, _unhandled)
    app.mount("/static", StaticFiles(directory=settings.frontend_dir / "static"), name="static")
    for router in (health, pages, otp, claims, admin, uploads, whatsapp):
        app.include_router(router.router)
    return app


app = create_app()
