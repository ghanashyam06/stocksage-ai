"""
Central configuration for StockSage AI backend.
"""
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SECRET_KEY = os.getenv("SECRET_KEY", "stocksage-dev-secret")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# ── Model hyperparameters (from Table IV of the paper) ──────────────────────
HIST_WINDOW_DAYS = 180          # Historical Agent lookback
TREND_WINDOW_DAYS = 10          # Current Trend Agent lookback
HIST_GRU_LAYERS = 2
HIST_GRU_UNITS = 64
HIST_DROPOUT = 0.2

TREND_GRU_UNITS = 32
TREND_DROPOUT = 0.3

META_GBT_DEPTH = 4
META_GBT_N_TREES = 300
META_GBT_LR = 0.05

TRANSACTION_COST = 0.001        # 0.1% per trade

# ── Trading thresholds (tuned on validation; can be overridden) ──────────────
TAU_BUY = 0.10
TAU_SELL = 0.10

# ── Default NSE stocks (NIFTY 50 sample across sectors) ─────────────────────
DEFAULT_WATCHLIST = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS",
    "LT.NS", "AXISBANK.NS", "WIPRO.NS", "HCLTECH.NS", "SUNPHARMA.NS",
    "BAJFINANCE.NS", "MARUTI.NS", "NTPC.NS", "ONGC.NS", "POWERGRID.NS",
]

BENCHMARK_TICKER = "^NSEI"      # NIFTY 50 as benchmark (equivalent to SPY)
