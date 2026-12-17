"""
StockSage AI — FastAPI application entry point.
"""
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# CORS — set ALLOWED_ORIGINS env var in Render dashboard
# e.g. "https://stocksage-frontend.onrender.com"
# Leave blank in dev to allow all origins.
_origins_env = os.getenv("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = (
    [o.strip() for o in _origins_env.split(",") if o.strip()]
    if _origins_env
    else ["*"]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Log startup info so Render logs confirm the service is live."""
    env  = os.getenv("ENVIRONMENT", "development")
    mdir = os.getenv("MODEL_DIR", "./saved_models")
    logger.info(f"StockSage AI starting — env={env} model_dir={mdir} cors={ALLOWED_ORIGINS}")
    os.makedirs(mdir, exist_ok=True)
    yield
    logger.info("StockSage AI shutting down.")


app = FastAPI(
    title="StockSage AI",
    description=(
        "Multi-Agent Meta-Ensemble Framework for Stock Trading "
        "Using Decoupled Trend and Historical Analysis"
    ),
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

app.include_router(router, prefix="/api")


@app.get("/")
def root():
    return {
        "name": "StockSage AI",
        "version": "1.0.0",
        "docs": "/api/docs",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "status": "running",
    }
