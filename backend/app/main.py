"""GrievanceIQ MP FastAPI entrypoint serving API routes and production React SPA."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.routers import analytics, datasets, interventions, warnings
from app.services.synthetic_data import ensure_seed_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("grievanceiq")

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        ds = ensure_seed_data(db)
        logger.info("Active dataset ready: id=%s, rows=%s", ds.id, ds.row_count)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    init_db()
    app = FastAPI(
        title="GrievanceIQ MP API",
        description="Grievance Root-Cause Intelligence and Repeat-Complaint Prevention Platform (Prototype)",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(Exception)
    async def safe_exception_handler(_request: Request, exc: Exception):
        logger.error("Unhandled internal error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal processing error occurred. No sensitive details were exposed."},
        )

    @app.api_route("/api/health", methods=["GET", "HEAD"], tags=["System"])
    def health_check():
        return {
            "status": "ok",
            "product": settings.app_name,
            "synthetic_disclaimer": settings.synthetic_label,
        }

    app.include_router(analytics.router)
    app.include_router(datasets.router)
    app.include_router(interventions.router)
    app.include_router(warnings.router)

    # Serve production-built React frontend if dist exists
    if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
        assets_dir = FRONTEND_DIST / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"detail": "API endpoint not found."})
            dist_root = FRONTEND_DIST.resolve()
            target = (dist_root / full_path).resolve()
            if full_path and target.is_relative_to(dist_root) and target.exists() and target.is_file():
                return FileResponse(target)
            return FileResponse(dist_root / "index.html")
    else:
        @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
        def root_fallback():
            return {
                "status": "ok",
                "product": settings.app_name,
                "docs": "/docs",
                "health": "/api/health",
            }

    return app


app = create_app()
