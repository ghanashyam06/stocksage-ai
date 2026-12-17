"""
Model store — saves and loads trained model files to/from Supabase.

Each trained ticker stores 6 files:
  {safe}_hist_model.pt, {safe}_hist_meta.pkl
  {safe}_trend_model.pt, {safe}_trend_meta.pkl
  {safe}_meta_xgb.json,  {safe}_meta_meta.pkl

They are base64-encoded and stored in a Supabase 'model_files' table.
On startup, models are downloaded from Supabase → written to MODEL_DIR.
This makes trained models persist across Render free-tier restarts.
"""
import os
import base64
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def _db():
    from utils.database import get_client
    return get_client()


def _model_dir() -> Path:
    from models.pipeline import MODEL_DIR
    p = Path(MODEL_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _file_suffixes():
    return [
        "_hist_model.pt",
        "_hist_meta.pkl",
        "_trend_model.pt",
        "_trend_meta.pkl",
        "_meta_xgb.json",
        "_meta_meta.pkl",
    ]


def _safe(ticker: str) -> str:
    return ticker.replace(".", "_").replace("^", "")


# ── Upload ──────────────────────────────────────────────────────────────────

def upload_models(ticker: str) -> bool:
    """
    Read all 6 model files for a ticker from disk and upload to Supabase.
    Called after training completes.
    """
    model_dir = _model_dir()
    safe = _safe(ticker)
    db = _db()

    files_uploaded = 0
    for suffix in _file_suffixes():
        filename = f"{safe}{suffix}"
        filepath = model_dir / filename
        if not filepath.exists():
            logger.warning(f"model_store: {filename} not found, skipping upload")
            continue
        try:
            data = filepath.read_bytes()
            b64  = base64.b64encode(data).decode("utf-8")
            # Upsert — update if exists, insert if not
            db.table("model_files").upsert({
                "ticker":    ticker,
                "filename":  filename,
                "content_b64": b64,
                "size_bytes":  len(data),
            }, on_conflict="ticker,filename").execute()
            files_uploaded += 1
        except Exception as e:
            logger.error(f"model_store: upload {filename} failed: {e}")

    logger.info(f"model_store: uploaded {files_uploaded}/6 files for {ticker}")
    return files_uploaded == 6


# ── Download ────────────────────────────────────────────────────────────────

def download_models(ticker: str) -> bool:
    """
    Download all 6 model files for a ticker from Supabase and write to disk.
    Returns True if all 6 files were restored, False otherwise.
    """
    model_dir = _model_dir()
    safe = _safe(ticker)
    db = _db()

    try:
        res = db.table("model_files").select("filename, content_b64") \
                .eq("ticker", ticker).execute()
    except Exception as e:
        logger.error(f"model_store: download query failed for {ticker}: {e}")
        return False

    if not res.data:
        return False

    written = 0
    for row in res.data:
        try:
            filepath = model_dir / row["filename"]
            data = base64.b64decode(row["content_b64"])
            filepath.write_bytes(data)
            written += 1
        except Exception as e:
            logger.error(f"model_store: write {row['filename']} failed: {e}")

    logger.info(f"model_store: restored {written}/{len(res.data)} files for {ticker}")
    return written >= 6


def models_in_db(ticker: str) -> bool:
    """Quick check: does Supabase have model files for this ticker?"""
    try:
        db = _db()
        res = db.table("model_files").select("filename", count="exact") \
                .eq("ticker", ticker).execute()
        return (res.count or 0) >= 6
    except Exception:
        return False


def all_tickers_in_db() -> list:
    """Return list of tickers that have all 6 model files in Supabase."""
    try:
        db = _db()
        res = db.table("model_files").select("ticker").execute()
        from collections import Counter
        counts = Counter(r["ticker"] for r in (res.data or []))
        return [t for t, c in counts.items() if c >= 6]
    except Exception:
        return []
