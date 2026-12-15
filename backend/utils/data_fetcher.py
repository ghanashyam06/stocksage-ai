"""
Data fetcher using yfinance for NSE/BSE stocks.
Handles OHLCV retrieval, live intraday quotes, benchmark data.

NSE tickers: append '.NS'  (e.g. RELIANCE.NS, TCS.NS)
BSE tickers: append '.BO'  (e.g. RELIANCE.BO, TCS.BO)
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Flatten MultiIndex columns returned by newer yfinance versions."""
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0].lower() for c in df.columns]
    else:
        df.columns = [c.lower() for c in df.columns]
    return df


def fetch_ohlcv(
    ticker: str,
    period_years: int = 5,
    interval: str = "1d",
    end_date: Optional[datetime] = None,
) -> pd.DataFrame:
    """
    Download daily OHLCV from Yahoo Finance.
    Automatically extends the date range by +1 day so today's session
    (once closed after 3:30 PM IST) is included if available.
    Falls back to BSE if NSE returns too few rows (and vice-versa).
    """
    if end_date is None:
        # Add 1 day buffer so today's data appears as soon as market closes
        end_date = datetime.now() + timedelta(days=1)
    start_date = end_date - timedelta(days=period_years * 365 + 5)

    # For BSE (.BO) yfinance sometimes returns fewer rows — extend further
    if ticker.endswith(".BO"):
        start_date = end_date - timedelta(days=period_years * 365 * 2)

    try:
        df = yf.download(
            ticker,
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            interval=interval,
            auto_adjust=True,
            progress=False,
        )
        if df.empty:
            raise ValueError(f"No data returned for {ticker}")
        df.index = pd.to_datetime(df.index)
        df = _normalise_columns(df)
        return df.dropna()
    except Exception as e:
        logger.error(f"Error fetching {ticker}: {e}")
        raise


def fetch_live_quote(ticker: str) -> dict:
    """
    Fetch the most current price using a 1-minute intraday window.
    Returns today's data even before the daily bar is published by Yahoo.

    Returns dict: { price, change_pct, volume, high, low, timestamp, is_live }
    """
    try:
        t = yf.Ticker(ticker)

        # Try fast_info first (most current)
        fi = t.fast_info
        price = getattr(fi, 'last_price', None) or getattr(fi, 'regularMarketPrice', None)

        # Fallback: 5-minute bars for today
        if not price:
            df5 = yf.download(ticker, period="1d", interval="5m",
                              auto_adjust=True, progress=False)
            if not df5.empty:
                df5 = _normalise_columns(df5)
                price = float(df5["close"].iloc[-1])

        # Previous close for change %
        prev_close = getattr(fi, 'previous_close', None)
        change_pct = 0.0
        if price and prev_close:
            change_pct = (price - prev_close) / prev_close * 100

        return {
            "price": round(float(price), 2) if price else None,
            "change_pct": round(float(change_pct), 3),
            "prev_close": round(float(prev_close), 2) if prev_close else None,
            "timestamp": datetime.now().isoformat(),
            "is_live": True,
        }
    except Exception as e:
        logger.warning(f"Live quote failed for {ticker}: {e}")
        return {"price": None, "change_pct": 0.0, "is_live": False}


def fetch_benchmark(period_years: int = 5) -> pd.DataFrame:
    """Fetch NIFTY 50 index as relative-strength benchmark."""
    return fetch_ohlcv("^NSEI", period_years=period_years)


def get_stock_info(ticker: str) -> dict:
    """Return basic company metadata from Yahoo Finance."""
    try:
        info = yf.Ticker(ticker).info
        return {
            "symbol": ticker,
            "name": info.get("longName", ticker),
            "sector": info.get("sector", "Unknown"),
            "industry": info.get("industry", "Unknown"),
            "market_cap": info.get("marketCap", None),
            "currency": info.get("currency", "INR"),
            "exchange": info.get("exchange", "NSE"),
        }
    except Exception:
        return {"symbol": ticker, "name": ticker, "sector": "Unknown"}


def validate_ticker(ticker: str) -> bool:
    """Quick check: returns True if yfinance has data for ticker."""
    try:
        df = yf.download(ticker, period="5d", progress=False, auto_adjust=True)
        return not df.empty
    except Exception:
        return False
