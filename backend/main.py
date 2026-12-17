"""
StockSage AI — FastAPI application entry point.

In production (Render) the React build lives at ../frontend/dist
and is served by FastAPI itself — ONE Render service for everything.

Auto-training: on startup, any stock in AUTO_TRAIN_TICKERS that has no
saved models is trained automatically in a background thread so the app
is ready without manual "Train Now" after every container restart.
"""
import logging
import os
import threading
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

# ── Paths ─────────────────────────────────────────────────────────────────────
_here     = Path(__file__).parent
_frontend = _here.parent / "frontend" / "dist"
SERVE_STATIC = _frontend.exists()

# ── Stocks to auto-train on startup ──────────────────────────────────────────
# These are pre-trained so users get instant predictions without clicking
# "Train Now". Add/remove tickers here; training is skipped if models exist.
_auto_train_env = os.getenv(
    "AUTO_TRAIN_TICKERS",
    "TCS.NS,RELIANCE.NS,INFY.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,BHARTIARTL.NS,WIPRO.NS,LT.NS,KOTAKBANK.NS"
)
AUTO_TRAIN_TICKERS = [t.strip() for t in _auto_train_env.split(",") if t.strip()]


def _auto_train_worker():
    """
    Background thread: for each default ticker —
    1. Try to restore from Supabase (instant, no retraining needed)
    2. If not in Supabase, train fresh and upload to Supabase
    """
    from models.pipeline import StockSagePipeline
    from utils.database import save_training_result
    from utils.model_store import models_in_db, download_models

    logger.info(f"Auto-train worker started for {len(AUTO_TRAIN_TICKERS)} tickers")

    for ticker in AUTO_TRAIN_TICKERS:
        try:
            p = StockSagePipeline(ticker, force_retrain=False)

            # Case 1: models already on disk (same container run)
            if p._models_exist():
                logger.info(f"Auto-train: {ticker} — on disk, loading")
                p.load()
                from api.routes import _pipelines
                _pipelines[ticker] = p
                continue

            # Case 2: models in Supabase — restore instantly
            if models_in_db(ticker):
                logger.info(f"Auto-train: {ticker} — restoring from Supabase…")
                if download_models(ticker) and p._models_exist():
                    p.load()
                    from api.routes import _pipelines
                    _pipelines[ticker] = p
                    logger.info(f"Auto-train: {ticker} — restored from Supabase ✓")
                    continue

            # Case 3: not anywhere — train from scratch
            logger.info(f"Auto-train: {ticker} — training from scratch…")
            p.load_data()
            p.engineer_features()
            metrics = p.train()   # train() now uploads to Supabase automatically

            from api.routes import _pipelines
            _pipelines[ticker] = p
            save_training_result(ticker, metrics)
            logger.info(f"Auto-train: {ticker} — trained & uploaded ✓  {metrics}")

        except Exception as e:
            logger.error(f"Auto-train: {ticker} — FAILED: {e}", exc_info=False)

    logger.info("Auto-train worker finished")


@asynccontextmanager
async def lifespan(app: FastAPI):
    env  = os.getenv("ENVIRONMENT", "development")
    mdir = os.getenv("MODEL_DIR", str(_here / "saved_models"))
    os.makedirs(mdir, exist_ok=True)
    logger.info(f"StockSage AI — env={env}  model_dir={mdir}")
    logger.info(f"Serving frontend static: {SERVE_STATIC} ({_frontend})")

    # Launch auto-training in a daemon thread so it doesn't block startup
    if os.getenv("ENVIRONMENT") == "production":
        t = threading.Thread(target=_auto_train_worker, daemon=True, name="auto-train")
        t.start()
        logger.info("Auto-train thread launched (background)")

    yield
    logger.info("StockSage AI shutting down.")


# ── App ───────────────────────────────────────────────────────────────────────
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

app.include_router(router, prefix="/api")


# ── Serve React SPA ───────────────────────────────────────────────────────────
if SERVE_STATIC:
    app.mount(
        "/assets",
        StaticFiles(directory=str(_frontend / "assets")),
        name="assets",
    )

    @app.get("/favicon.svg")
    def favicon():
        return FileResponse(str(_frontend / "favicon.svg"))

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404)
        index = _frontend / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return {"error": "Frontend not built"}

else:
    @app.get("/")
    def root():
        return {
            "name": "StockSage AI",
            "version": "1.0.0",
            "docs": "/api/docs",
            "note": "Dev mode — run React frontend separately on port 3000",
        }
