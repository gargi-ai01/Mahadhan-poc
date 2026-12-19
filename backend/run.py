"""Start the development server: `python run.py` from the backend folder."""
from __future__ import annotations

import uvicorn

from app.core.config import BACKEND_DIR

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        app_dir=str(BACKEND_DIR),
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[str(BACKEND_DIR / "app"), str(BACKEND_DIR.parent / "frontend")],
    )
