"""
StockSage AI — FastAPI application entry point.
"""
import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

# In production set ALLOWED_ORIGINS="https://your-app.vercel.app" in env vars
_origins_env = os.getenv("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = (
    [o.strip() for o in _origins_env.split(",") if o.strip()]
    if _origins_env
    else ["*"]   # dev: allow all
)

app = FastAPI(
    title="StockSage AI",
    description=(
        "Multi-Agent Meta-Ensemble Framework for Stock Trading "
        "Using Decoupled Trend and Historical Analysis"
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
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
    }
