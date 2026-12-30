"""FastAPI main application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .bootstrap import seed_initial_admin
from .config import get_settings
from .database import create_all_tables, dispose_engine, get_engine, get_session_factory
from .routers import analytics, auth, detections, devices, exports, potholes, system


@asynccontextmanager
async def lifespan(_app: FastAPI):
    cfg = get_settings()
    cfg.evidence_root_path.mkdir(parents=True, exist_ok=True)
    if cfg.AUTO_CREATE_TABLES:
        create_all_tables(get_engine())
    session_factory = get_session_factory()
    db = session_factory()
    try:
        seed_initial_admin(db, cfg)
    finally:
        db.close()
    try:
        yield
    finally:
        dispose_engine()


def create_app() -> FastAPI:
    cfg = get_settings()
    application = FastAPI(
        title=cfg.APP_NAME,
        version=cfg.APP_VERSION,
        description=(
            "Central REST API for RTQI Pothole Detection, Geo-Tagging & Monitoring System"
        ),
        lifespan=lifespan,
    )

    origins = (
        ["*"]
        if cfg.CORS_ORIGINS.strip() == "*"
        else [o.strip() for o in cfg.CORS_ORIGINS.split(",") if o.strip()]
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = cfg.API_V1_PREFIX
    application.include_router(auth.router, prefix=prefix)
    application.include_router(devices.router, prefix=prefix)
    application.include_router(detections.router, prefix=prefix)
    application.include_router(potholes.router, prefix=prefix)
    application.include_router(analytics.router, prefix=prefix)
    application.include_router(exports.router, prefix=prefix)
    application.include_router(system.router, prefix=prefix)

    dashboard_dir = Path(__file__).resolve().parent.parent.parent / "dashboard"
    if dashboard_dir.is_dir():
        application.mount(
            "/",
            StaticFiles(directory=str(dashboard_dir), html=True),
            name="dashboard",
        )

    return application


app = create_app()
