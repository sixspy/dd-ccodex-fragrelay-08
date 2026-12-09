"""FragRelay ASGI application — mesh burst fragment relay."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.fragrelay.cut_registry import list_cuts, mount_cut_routes
from backend.fragrelay.routes.api import router as api_router
from backend.fragrelay.seed import bootstrap_database

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

app = FastAPI(title="FragRelay", description="应急 Mesh 分片突发与位图重装网关", version="0.1.0")


@app.on_event("startup")
def _startup() -> None:
    bootstrap_database()


app.include_router(api_router)
cuts_router = __import__("fastapi").APIRouter(prefix="/api", tags=["cuts"])
mount_cut_routes(cuts_router)
app.include_router(cuts_router)

if FRONTEND.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND)), name="assets")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


@app.get("/api/meta/cuts")
def meta_cuts():
    return {"cuts": list_cuts()}