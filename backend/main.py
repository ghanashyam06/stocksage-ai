"""
StockSage AI — FastAPI application entry point.

In production (Render) the React build lives at ../frontend/dist
and is served by FastAPI itself, so only ONE Render service is needed.
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── CORS ──────────────────────────────────────────────────────────────────────
_origins_env = os.getenv("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = (
    [o.strip() for o in _origins_env.split(",") if o.strip()]
    if _origins_env
    else ["*"]
)

# ── Frontend build path ───────────────────────────────────────────────────────
# Render build script runs "npm run build" in /frontend, output → /frontend/dist
# We mount that at "/" so the React SPA is served by the same process.
_here        = Path(__file__).parent          # …/backend
_frontend    = _here.parent / "frontend" / "dist"
SERVE_STATIC = _frontend.exists()


@asynccontextmanager
async def lifespan(app: FastAPI):
    env  = os.getenv("ENVIRONMENT", "development")
    mdir = os.getenv("MODEL_DIR", str(_here / "saved_models"))
    logger.info(f"StockSage AI — env={env}  model_dir={mdir}  cors={ALLOWED_ORIGINS}")
    logger.info(f"Serving frontend static: {SERVE_STATIC} ({_frontend})")
    os.makedirs(mdir, exist_ok=True)
    yield


app = FastAPI(
    title="StockSage AI",
    description="Multi-Agent Meta-Ensemble Framework for Stock Trading",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routes ────────────────────────────────────────────────────────────────
app.include_router(router, prefix="/api")


# ── Serve React SPA ───────────────────────────────────────────────────────────
# Mount static assets (JS/CSS/images) from the frontend build.
# Any route not matched by the API falls through to index.html (React Router).
if SERVE_STATIC:
    # Static assets (hashed filenames like index-abc123.js)
    app.mount("/assets", StaticFiles(directory=str(_frontend / "assets")), name="assets")

    @app.get("/favicon.svg")
    def favicon():
        return FileResponse(str(_frontend / "favicon.svg"))

    # Catch-all: return index.html for any non-API path so React Router works
    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        # Don't intercept API routes
        if full_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404)
        index = _frontend / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return {"error": "Frontend not built. Run: cd frontend && npm run build"}

else:
    # Dev mode — no static files, just the API
    @app.get("/")
    def root():
        return {
            "name": "StockSage AI",
            "version": "1.0.0",
            "docs": "/api/docs",
            "note": "Frontend not found. In dev, run the React app separately on port 3000.",
        }
