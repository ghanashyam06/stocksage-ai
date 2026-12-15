"""
FastAPI route definitions for StockSage AI.
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel
from typing import Optional, List
import logging
import os

from models.pipeline import StockSagePipeline
from models.backtester import (
    simulate_portfolio,
    evaluate,
)
from utils.data_fetcher import fetch_ohlcv, fetch_benchmark, get_stock_info, validate_ticker
from utils import database as db
from config import DEFAULT_WATCHLIST

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory pipeline cache (one per ticker)
_pipelines: dict = {}


def _get_pipeline(ticker: str, force_retrain: bool = False) -> StockSagePipeline:
    key = ticker.upper()
    if key not in _pipelines or force_retrain:
        p = StockSagePipeline(key, force_retrain=force_retrain)
        p.ensure_ready()
        _pipelines[key] = p
    return _pipelines[key]


# ── Health ────────────────────────────────────────────────────────────────────

@router.get("/health")
def health():
    return {"status": "ok", "service": "StockSage AI"}


# ── Stock search / info ───────────────────────────────────────────────────────

@router.get("/stocks/search")
def search_stock(q: str = Query(..., min_length=1)):
    """
    Fuzzy-match a ticker or company name.
    Returns info if ticker is valid for NSE/BSE.
    """
    ticker = q.upper()
    # Try NSE first
    for suffix in [".NS", ".BO", ""]:
        t = ticker + suffix if not ticker.endswith((".NS", ".BO")) else ticker
        if validate_ticker(t):
            info = get_stock_info(t)
            return {"found": True, "ticker": t, **info}
    return {"found": False, "ticker": q}


@router.get("/stocks/info/{ticker:path}")
def stock_info(ticker: str):
    info = get_stock_info(ticker)
    return info


@router.get("/stocks/ohlcv/{ticker:path}")
def ohlcv(ticker: str, period: int = Query(1, ge=1, le=10)):
    """Return OHLCV data for charting (period in years)."""
    try:
        df = fetch_ohlcv(ticker, period_years=period)
        result = df.reset_index()
        result.columns = [str(c) for c in result.columns]
        return {
            "ticker": ticker,
            "data": result.tail(500).to_dict(orient="records"),
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── Prediction ────────────────────────────────────────────────────────────────

@router.get("/predict/{ticker:path}")
def predict(ticker: str, save: bool = True):
    """
    Run the full three-model pipeline for a ticker and return the prediction.
    Models are trained on first call and cached thereafter.
    """
    try:
        pipeline = _get_pipeline(ticker.upper())
        result = pipeline.predict()
        if save:
            db.save_prediction(result)
        return result
    except Exception as e:
        logger.exception(f"Prediction failed for {ticker}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predict/batch")
def predict_batch(tickers: str = Query(..., description="Comma-separated tickers")):
    """Run predictions for multiple tickers (watchlist scan)."""
    ticker_list = [t.strip().upper() for t in tickers.split(",")]
    results = []
    for t in ticker_list[:10]:  # cap at 10 for safety
        try:
            pipeline = _get_pipeline(t)
            results.append(pipeline.predict())
        except Exception as e:
            results.append({"ticker": t, "error": str(e)})
    return {"results": results}


# ── Training ──────────────────────────────────────────────────────────────────

class TrainRequest(BaseModel):
    ticker: str
    force_retrain: bool = False


@router.post("/train")
def train(req: TrainRequest, background_tasks: BackgroundTasks):
    """
    Kick off (or re-train) all three models for a ticker.
    Training is offloaded to a background task.
    """
    def _train_task():
        try:
            p = StockSagePipeline(req.ticker.upper(), force_retrain=req.force_retrain)
            p.load_data()
            p.engineer_features()
            metrics = p.train()
            _pipelines[req.ticker.upper()] = p
            # Create a fresh db client inside the thread
            from utils.database import save_training_result
            save_training_result(req.ticker, metrics)
            logger.info(f"Training complete for {req.ticker}: {metrics}")
        except Exception as e:
            logger.error(f"Training failed for {req.ticker}: {e}", exc_info=True)

    background_tasks.add_task(_train_task)
    return {
        "message": f"Training started for {req.ticker}",
        "status": "queued",
    }


@router.get("/train/status/{ticker:path}")
def train_status(ticker: str):
    """Check whether a ticker has trained models available."""
    key = ticker.upper()
    safe = key.replace(".", "_").replace("^", "")
    model_dir = os.path.join(os.path.dirname(__file__), "..", "saved_models")
    hist_exists  = os.path.exists(os.path.join(model_dir, f"{safe}_hist_model.pt"))
    trend_exists = os.path.exists(os.path.join(model_dir, f"{safe}_trend_model.pt"))
    meta_exists  = os.path.exists(os.path.join(model_dir, f"{safe}_meta_xgb.json"))
    trained = hist_exists and trend_exists and meta_exists
    in_pipeline = key in _pipelines

    history = db.get_predictions(key, limit=1)
    last_trained = None
    try:
        from utils.database import get_client as _gc
        r = _gc().table("training_history").select("trained_at, metrics") \
                 .eq("ticker", key).order("trained_at", desc=True).limit(1).execute()
        if r.data:
            last_trained = r.data[0]
    except Exception:
        pass

    return {
        "ticker": key,
        "models_saved": trained,
        "in_memory": in_pipeline,
        "last_trained": last_trained,
    }


# ── Backtest ──────────────────────────────────────────────────────────────────

@router.get("/backtest/{ticker:path}")
def backtest(ticker: str, period: int = Query(2, ge=1, le=5)):
    """
    Run a walk-forward backtest for the ticker and return performance metrics.
    Uses the trained meta-model on out-of-sample data.
    """
    try:
        pipeline = _get_pipeline(ticker.upper())

        df = fetch_ohlcv(ticker, period_years=period)
        benchmark = fetch_benchmark(period_years=period)

        from utils.feature_engineering import build_historical_features, build_trend_features
        import numpy as np

        hist_feat = build_historical_features(df, benchmark)
        trend_feat = build_trend_features(df)

        # Collect rolling predictions
        actions = []
        y_pred = []
        y_true = []

        hw = pipeline.hist_agent.window
        tw = pipeline.trend_agent.window

        min_start = max(hw, tw)
        prices_index = df.index

        for i in range(min_start, len(df) - 1):
            h_slice = hist_feat.iloc[:i]
            t_slice = trend_feat.iloc[:i]

            try:
                s_h, c_h, pred_h, _ = pipeline.hist_agent.predict(h_slice)
                s_c, c_c, pred_c, _ = pipeline.trend_agent.predict(t_slice)
                action, _, _, _ = pipeline.meta_model.decide(s_h, c_h, s_c, c_c)
                actions.append(action)
                pred_map = {"SELL": 0, "HOLD": 1, "BUY": 2}
                y_pred.append(pred_map[action])

                # Ground truth
                future_ret = (
                    df["close"].iloc[i + 1] - df["close"].iloc[i]
                ) / df["close"].iloc[i]
                if future_ret > 0.005:
                    y_true.append(2)
                elif future_ret < -0.005:
                    y_true.append(0)
                else:
                    y_true.append(1)
            except Exception:
                actions.append("HOLD")
                y_pred.append(1)
                y_true.append(1)

        if not actions:
            raise HTTPException(status_code=400, detail="Insufficient data for backtest")

        prices_slice = df["close"].iloc[min_start:]
        portfolio_df = simulate_portfolio(prices_slice.reset_index(drop=True), actions)

        bm_returns = benchmark["close"].pct_change().dropna()
        report = evaluate(
            portfolio_df,
            y_true=np.array(y_true),
            y_pred=np.array(y_pred),
            benchmark_returns=bm_returns.iloc[-len(portfolio_df):],
        )

        # Save equity curve (last 200 points for chart)
        report["equity_curve"] = portfolio_df[["date", "portfolio_value", "action"]].tail(200).to_dict(orient="records")
        report["ticker"] = ticker

        db.save_backtest(ticker, report)
        return report

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Backtest failed for {ticker}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Watchlist ─────────────────────────────────────────────────────────────────

@router.get("/watchlist")
def get_watchlist():
    return db.get_watchlist()


class WatchlistItem(BaseModel):
    ticker: str
    name: Optional[str] = ""


@router.post("/watchlist")
def add_watchlist(item: WatchlistItem):
    return db.add_to_watchlist(item.ticker, item.name)


@router.delete("/watchlist/{ticker:path}")
def remove_watchlist(ticker: str):
    db.remove_from_watchlist(ticker)
    return {"message": f"{ticker} removed"}


# ── Prediction history ────────────────────────────────────────────────────────

@router.get("/history/{ticker:path}")
def prediction_history(ticker: str, limit: int = 30):
    return db.get_predictions(ticker, limit=limit)


# ── Backtest history ──────────────────────────────────────────────────────────

@router.get("/backtests/{ticker:path}")
def backtest_history(ticker: str, limit: int = 5):
    return db.get_backtests(ticker, limit=limit)


# ── Default watchlist (seed) ──────────────────────────────────────────────────

@router.get("/stocks/default")
def default_watchlist():
    return {"tickers": DEFAULT_WATCHLIST}
