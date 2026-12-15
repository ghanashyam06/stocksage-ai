"""
Supabase database client and helpers.
Stores: predictions, watchlists, backtest results, training history.
"""
import os
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY
from datetime import datetime
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)

_client: Optional[Client] = None


def get_client() -> Client:
    """
    Returns a Supabase client using the service role key when available
    (bypasses RLS for backend operations), falling back to the anon key.
    The service role key should NEVER be exposed to the browser.
    """
    global _client
    if _client is None:
        if not SUPABASE_URL:
            raise ValueError("SUPABASE_URL must be set in .env")
        # Prefer service role key for backend — bypasses RLS
        key = SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY
        if not key:
            raise ValueError("SUPABASE_ANON_KEY or SUPABASE_SERVICE_ROLE_KEY must be set in .env")
        _client = create_client(SUPABASE_URL, key)
    return _client


# ── Predictions ──────────────────────────────────────────────────────────────

def save_prediction(prediction: dict) -> dict:
    """Persist a full prediction result to supabase."""
    db = get_client()
    record = {
        "ticker": prediction["ticker"],
        "timestamp": prediction["timestamp"],
        "current_price": prediction["current_price"],
        "action": prediction["meta_model"]["action"],
        "meta_confidence": prediction["meta_model"]["confidence"],
        "hist_score": prediction["historical_agent"]["directional_score"],
        "hist_confidence": prediction["historical_agent"]["confidence"],
        "trend_score": prediction["trend_agent"]["directional_score"],
        "trend_confidence": prediction["trend_agent"]["confidence"],
        "regime_volatility": prediction["risk"]["regime_volatility"],
        "agents_agree": prediction["risk"]["agents_agree"],
        "full_payload": prediction,
    }
    try:
        res = db.table("predictions").insert(record).execute()
        return res.data[0] if res.data else {}
    except Exception as e:
        logger.error(f"Failed to save prediction: {e}")
        return {}


def get_predictions(ticker: str, limit: int = 50) -> List[dict]:
    db = get_client()
    try:
        res = (
            db.table("predictions")
            .select("*")
            .eq("ticker", ticker)
            .order("timestamp", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []
    except Exception as e:
        logger.error(f"Failed to fetch predictions: {e}")
        return []


# ── Watchlist ─────────────────────────────────────────────────────────────────

def get_watchlist(user_id: str = "default") -> List[dict]:
    db = get_client()
    try:
        res = (
            db.table("watchlist")
            .select("*")
            .eq("user_id", user_id)
            .execute()
        )
        return res.data or []
    except Exception as e:
        logger.error(f"Failed to fetch watchlist: {e}")
        return []


def add_to_watchlist(ticker: str, name: str = "", user_id: str = "default") -> dict:
    db = get_client()
    try:
        res = (
            db.table("watchlist")
            .upsert(
                {"user_id": user_id, "ticker": ticker, "name": name},
                on_conflict="user_id,ticker",
            )
            .execute()
        )
        return res.data[0] if res.data else {}
    except Exception as e:
        logger.error(f"Failed to add to watchlist: {e}")
        return {}


def remove_from_watchlist(ticker: str, user_id: str = "default"):
    db = get_client()
    try:
        db.table("watchlist").delete().eq("ticker", ticker).eq("user_id", user_id).execute()
    except Exception as e:
        logger.error(f"Failed to remove from watchlist: {e}")


# ── Training history ──────────────────────────────────────────────────────────

def save_training_result(ticker: str, metrics: dict):
    db = get_client()
    try:
        db.table("training_history").insert({
            "ticker": ticker,
            "trained_at": datetime.now().isoformat(),
            "metrics": metrics,
        }).execute()
    except Exception as e:
        logger.error(f"Failed to save training result: {e}")


# ── Backtest results ──────────────────────────────────────────────────────────

def save_backtest(ticker: str, result: dict):
    db = get_client()
    try:
        db.table("backtest_results").insert({
            "ticker": ticker,
            "run_at": datetime.now().isoformat(),
            "result": result,
        }).execute()
    except Exception as e:
        logger.error(f"Failed to save backtest: {e}")


def get_backtests(ticker: str, limit: int = 10) -> List[dict]:
    db = get_client()
    try:
        res = (
            db.table("backtest_results")
            .select("*")
            .eq("ticker", ticker)
            .order("run_at", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []
    except Exception as e:
        logger.error(f"Failed to get backtests: {e}")
        return []
