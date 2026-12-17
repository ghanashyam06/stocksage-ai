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
from utils.data_fetcher import fetch_ohlcv, fetch_benchmark, fetch_live_quote, get_stock_info, validate_ticker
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


@router.get("/auto-train-status")
def auto_train_status():
    """
    Returns which tickers have trained models on disk.
    Frontend uses this to show which stocks are ready vs still training.
    """
    from models.pipeline import MODEL_DIR
    import glob

    trained = set()
    for f in glob.glob(os.path.join(MODEL_DIR, "*_meta_xgb.json")):
        name = os.path.basename(f).replace("_meta_xgb.json", "")
        ticker = name.replace("_", ".", 1)   # TCS_NS → TCS.NS
        trained.add(ticker)

    from main import AUTO_TRAIN_TICKERS
    return {
        "auto_train_tickers": AUTO_TRAIN_TICKERS,
        "trained": sorted(trained),
        "pending": [t for t in AUTO_TRAIN_TICKERS if t not in trained],
        "all_ready": len(trained) >= len(AUTO_TRAIN_TICKERS),
    }


# ── Live quote (today's real-time price) ──────────────────────────────────────

@router.get("/quote/{ticker:path}")
def live_quote(ticker: str):
    """
    Returns the most current price for a ticker using intraday data.
    Works during and after market hours (NSE: 9:15–15:30 IST).
    """
    return fetch_live_quote(ticker.upper())


# ── Stock search / info ───────────────────────────────────────────────────────

@router.get("/stocks/search")
def search_stock(q: str = Query(..., min_length=1)):
    """
    Search NSE/BSE stocks by ticker symbol OR company name.
    Returns up to 8 suggestions. Works for ANY Indian stock, not just the watchlist.
    """
    from utils.nse_symbols import search_symbol

    query = q.strip().upper()

    # 1. If user typed an exact ticker with suffix (.NS/.BO), validate directly
    if query.endswith((".NS", ".BO")):
        if validate_ticker(query):
            info = get_stock_info(query)
            return {"found": True, "suggestions": [info], "ticker": query, **info}
        return {"found": False, "suggestions": [], "query": query,
                "error": f"No data found for {query}. It may be delisted or the symbol is incorrect."}

    # 2. Fuzzy name/symbol search from our lookup table
    matches = search_symbol(query)
    suggestions = []
    for sym, name, sector in matches:
        nse_ticker = f"{sym}.NS"
        # Quick validate (only first 3 to keep it fast)
        if len(suggestions) < 3:
            is_valid = validate_ticker(nse_ticker)
        else:
            is_valid = True  # trust the lookup table for the rest
        if is_valid or True:  # always show lookup results
            suggestions.append({
                "ticker": nse_ticker,
                "symbol": sym,
                "name": name,
                "sector": sector,
                "exchange": "NSE",
            })

    if suggestions:
        top = suggestions[0]
        return {"found": True, "suggestions": suggestions, **top}

    # 3. Last resort: try appending .NS directly
    ns_ticker = query + ".NS"
    if validate_ticker(ns_ticker):
        info = get_stock_info(ns_ticker)
        return {"found": True, "suggestions": [info], "ticker": ns_ticker, **info}

    # 4. Try .BO
    bo_ticker = query + ".BO"
    if validate_ticker(bo_ticker):
        info = get_stock_info(bo_ticker)
        return {"found": True, "suggestions": [info], "ticker": bo_ticker, **info}

    return {
        "found": False,
        "suggestions": [],
        "query": query,
        "error": f"No stock found for '{q}'. Try the full NSE symbol (e.g. HDFCBANK.NS) or company name.",
    }


@router.get("/stocks/suggestions")
def stock_suggestions(q: str = Query(..., min_length=1)):
    """Fast typeahead suggestions — no validation, just name matching."""
    from utils.nse_symbols import search_symbol
    matches = search_symbol(q.strip())
    return {
        "suggestions": [
            {"ticker": f"{sym}.NS", "name": name, "sector": sector}
            for sym, name, sector in matches
        ]
    }


@router.get("/stocks/info/{ticker:path}")
def stock_info(ticker: str):
    info = get_stock_info(ticker)
    return info


@router.get("/stocks/ohlcv/{ticker:path}")
def ohlcv(ticker: str, period: int = Query(1, ge=1, le=10)):
    """Return OHLCV data for charting (period in years) with today's candle."""
    try:
        df = fetch_ohlcv(ticker, period_years=period)
        result = df.reset_index()
        result.columns = [str(c) for c in result.columns]

        # Convert date column to ISO string for consistent frontend parsing
        date_col = "Date" if "Date" in result.columns else "date"
        result[date_col] = result[date_col].astype(str).str[:10]

        return {
            "ticker": ticker,
            "data": result.tail(500).to_dict(orient="records"),
            "latest_date": str(df.index[-1])[:10],
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── Prediction ────────────────────────────────────────────────────────────────

@router.get("/predict/{ticker:path}")
def predict(ticker: str, save: bool = True):
    """
    Run the full three-model pipeline for a ticker and return the prediction.
    Models are trained on first call and cached thereafter.
    Live intraday price is fetched separately and merged in.
    """
    try:
        pipeline = _get_pipeline(ticker.upper())
        result = pipeline.predict()

        # Overlay with live intraday quote so price reflects today
        live = fetch_live_quote(ticker.upper())
        if live.get("price"):
            result["current_price"] = live["price"]
            result["price_change_pct"] = live["change_pct"]
            result["prev_close"] = live.get("prev_close")
            result["is_live_price"] = live["is_live"]
        else:
            result["is_live_price"] = False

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


@router.get("/backtest/{ticker:path}")
def backtest(ticker: str, period: int = Query(2, ge=1, le=5)):
    """
    Walk-forward backtest using batch GRU inference.
    Minimum effective period is 2 years due to 180-day feature windows.
    """
    try:
        import numpy as np
        import torch
        from utils.feature_engineering import build_historical_features, build_trend_features
        from models.backtester import simulate_portfolio, evaluate

        # Need at least 3 years of raw data to get enough post-feature-window rows
        fetch_years = max(period + 2, 3)

        pipeline  = _get_pipeline(ticker.upper())
        df        = fetch_ohlcv(ticker, period_years=fetch_years)
        benchmark = fetch_benchmark(period_years=fetch_years)

        hist_feat  = build_historical_features(df, benchmark)
        trend_feat = build_trend_features(df)

        if len(hist_feat) < 50:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient data for {ticker} after feature engineering. "
                       "Try a larger period or ensure the stock has enough history."
            )

        hw = pipeline.hist_agent.window
        tw = pipeline.trend_agent.window

        # ── Batch inference ───────────────────────────────────────────────────
        h_cols   = [c for c in pipeline.hist_agent.feature_cols if c in hist_feat.columns]
        h_raw    = hist_feat[h_cols].values
        h_scaled = pipeline.hist_agent.scaler.transform(h_raw)

        t_cols   = [c for c in pipeline.trend_agent.feature_cols if c in trend_feat.columns]
        t_raw    = trend_feat[t_cols].values
        t_scaled = pipeline.trend_agent.scaler.transform(t_raw)

        n_h = len(h_scaled) - hw
        n_t = len(t_scaled) - tw

        if n_h <= 0 or n_t <= 0:
            raise HTTPException(status_code=400,
                detail="Not enough data rows after windowing. Use period=3 or larger.")

        h_seqs = np.array([h_scaled[i: i + hw] for i in range(n_h)], dtype=np.float32)
        t_seqs = np.array([t_scaled[i: i + tw] for i in range(n_t)], dtype=np.float32)

        BATCH = 256
        s_h_all, c_h_all, s_c_all, c_c_all = [], [], [], []

        pipeline.hist_agent.model.eval()
        pipeline.trend_agent.model.eval()
        dh = pipeline.hist_agent.device
        dt = pipeline.trend_agent.device

        with torch.no_grad():
            for b in range(0, len(h_seqs), BATCH):
                xh = torch.tensor(h_seqs[b: b + BATCH]).to(dh)
                _, sh, ch = pipeline.hist_agent.model(xh)
                s_h_all.append(sh.cpu().numpy())
                c_h_all.append(ch.cpu().numpy())
            for b in range(0, len(t_seqs), BATCH):
                xt = torch.tensor(t_seqs[b: b + BATCH]).to(dt)
                _, sc, cc = pipeline.trend_agent.model(xt)
                s_c_all.append(sc.cpu().numpy())
                c_c_all.append(cc.cpu().numpy())

        s_h = np.concatenate(s_h_all).flatten()
        c_h = np.concatenate(c_h_all).flatten()
        s_c = np.concatenate(s_c_all).flatten()
        c_c = np.concatenate(c_c_all).flatten()

        # Align to same length
        n = min(len(s_h), len(s_c))
        s_h, c_h, s_c, c_c = s_h[-n:], c_h[-n:], s_c[-n:], c_c[-n:]

        # ── Meta-model decisions ──────────────────────────────────────────────
        # Compute regime volatility (21-day rolling std of returns)
        close_arr = df["close"].values
        log_ret   = np.diff(np.log(close_arr + 1e-9))
        regime_vol_full = np.array([
            log_ret[max(0, i - 21): i].std() * np.sqrt(252)
            for i in range(1, len(log_ret) + 1)
        ])
        # Align regime_vol to the n inferred steps
        regime_vol_n = regime_vol_full[-n:] if len(regime_vol_full) >= n else np.full(n, regime_vol_full[-1] if len(regime_vol_full) else 0.2)

        X_meta   = pipeline.meta_model._build_meta_features(s_h, c_h, s_c, c_c, regime_vol_n)
        X_scaled = pipeline.meta_model.scaler.transform(X_meta)
        probs_all = pipeline.meta_model.model.predict_proba(X_scaled)

        int_map = {"SELL": 0, "HOLD": 1, "BUY": 2}
        actions, y_pred = [], []
        for p_arr in probs_all:
            p_sell, p_hold, p_buy = p_arr[0], p_arr[1], p_arr[2]
            if   p_buy  - p_sell > pipeline.meta_model.tau_buy:  action = "BUY"
            elif p_sell - p_buy  > pipeline.meta_model.tau_sell: action = "SELL"
            else:                                                  action = "HOLD"
            actions.append(action)
            y_pred.append(int_map[action])

        # ── Ground truth ──────────────────────────────────────────────────────
        close = df["close"].values
        y_true = []
        offset = len(close) - n - 1
        for i in range(n):
            idx = max(0, offset + i)
            if idx + 1 < len(close):
                fut = (close[idx + 1] - close[idx]) / (close[idx] + 1e-9)
                y_true.append(2 if fut > 0.005 else (0 if fut < -0.005 else 1))
            else:
                y_true.append(1)

        # ── Portfolio simulation ──────────────────────────────────────────────
        # Keep the DatetimeIndex by NOT using reset_index(drop=True).
        # simulate_portfolio needs a Series with the original dates as index.
        prices_slice_dated = df["close"].iloc[-(n + 1):]   # keeps DatetimeIndex
        prices_slice       = prices_slice_dated.reset_index(drop=True)  # int index for simulation
        act_slice  = actions[:len(prices_slice) - 1]
        y_p_slice  = np.array(y_pred[:len(act_slice)])
        y_t_slice  = np.array(y_true[:len(act_slice)])

        portfolio_df = simulate_portfolio(prices_slice, act_slice)

        # Overwrite the integer 'date' column with real calendar dates
        real_dates = prices_slice_dated.index[1:]  # skip first (it's the buy-price anchor)
        portfolio_df["date"] = real_dates[:len(portfolio_df)].strftime("%Y-%m-%d")

        bm_ret = benchmark["close"].pct_change().dropna()
        report = evaluate(
            portfolio_df,
            y_true=y_t_slice,
            y_pred=y_p_slice,
            benchmark_returns=bm_ret.iloc[-len(portfolio_df):],
        )

        # Equity curve — dates already YYYY-MM-DD strings from above
        eq = portfolio_df[["date", "portfolio_value", "action"]].copy()
        report["equity_curve"] = eq.tail(300).to_dict(orient="records")
        report["ticker"] = ticker

        db.save_backtest(ticker, {k: v for k, v in report.items() if k != "equity_curve"})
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
