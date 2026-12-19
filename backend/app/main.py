import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import ROOT_DIR
from app.routers import api, pages
from app.seed import init_db

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Mahadhan Invoice Rewards")
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")
app.include_router(pages.router)
app.include_router(api.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    (ROOT_DIR / "uploads").mkdir(parents=True, exist_ok=True)
