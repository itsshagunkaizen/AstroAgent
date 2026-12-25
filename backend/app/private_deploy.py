from pathlib import Path
from fastapi.staticfiles import StaticFiles
from app.main import app

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if not DIST.is_dir():
    raise RuntimeError("Frontend production build is missing.")

app.mount("/", StaticFiles(directory=str(DIST), html=True), name="frontend")
