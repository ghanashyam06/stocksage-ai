"""
Data fetcher using yfinance for NSE/BSE stocks.
Handles OHLCV retrieval, benchmark data, and caching.
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def fetch_ohlcv(
    ticker: str,
    period_years: int = 5,
    interval: str = "1d",
    end_date: Optional[datetime] = None,
) -> pd.DataFrame:
    """
    Download daily OHLCV from Yahoo Finance.

    For NSE stocks append '.NS'  (e.g. RELIANCE.NS)
    For BSE stocks append '.BO'  (e.g. RELIANCE.BO)
    """
    if end_date is None:
        end_date = datetime.now()
    start_date = end_date - timedelta(days=period_years * 365)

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
        # yfinance ≥ 0.2.x may return MultiIndex columns (Price, Ticker)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0].lower() for c in df.columns]
        else:
            df.columns = [c.lower() for c in df.columns]
        return df.dropna()
    except Exception as e:
        logger.error(f"Error fetching {ticker}: {e}")
        raise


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
