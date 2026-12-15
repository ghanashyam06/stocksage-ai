"""
Feature engineering as described in Section IV-B of the paper.

Two separate feature sets are built, one per horizon:
  - Historical Agent vector H_t  (long rolling window, 100–250 days)
  - Current Trend vector  C_t    (short rolling window, 5–20 days)

We use logarithmic returns, a robust IQR scaler, and technical indicators
from the `ta` library.
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import RobustScaler
import ta
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


# ── Low-level helpers ────────────────────────────────────────────────────────

def log_returns(series: pd.Series) -> pd.Series:
    return np.log(series / series.shift(1))


def rolling_volatility(returns: pd.Series, window: int) -> pd.Series:
    return returns.rolling(window).std() * np.sqrt(252)


def max_drawdown_series(prices: pd.Series, window: int) -> pd.Series:
    roll_max = prices.rolling(window).max()
    dd = (prices - roll_max) / roll_max
    return dd


# ── Historical Agent features (long-horizon, ~180 days lookback) ─────────────

def build_historical_features(
    df: pd.DataFrame,
    benchmark: pd.DataFrame = None,
    window: int = 180,
) -> pd.DataFrame:
    """
    H_t: multi-horizon moving averages, long-run momentum (63d/252d return),
    realized volatility, drawdown statistics, and relative-to-benchmark valuation.
    """
    feat = pd.DataFrame(index=df.index)
    close = df["close"]
    ret = log_returns(close).fillna(0)

    # Moving averages
    for w in [20, 50, 100, 200]:
        feat[f"ma_{w}"] = close.rolling(w).mean()
        feat[f"ma_ratio_{w}"] = close / feat[f"ma_{w}"]

    # Long-run momentum
    for d in [21, 63, 126, 252]:
        feat[f"mom_{d}d"] = close.pct_change(d)

    # Realized volatility
    for w in [21, 63]:
        feat[f"rvol_{w}d"] = rolling_volatility(ret, w)

    # Drawdown
    feat["dd_90d"] = max_drawdown_series(close, 90)
    feat["dd_180d"] = max_drawdown_series(close, window)

    # RSI (long-period)
    feat["rsi_14"] = ta.momentum.RSIIndicator(close, window=14).rsi()
    feat["rsi_28"] = ta.momentum.RSIIndicator(close, window=28).rsi()

    # MACD
    macd = ta.trend.MACD(close)
    feat["macd"] = macd.macd()
    feat["macd_signal"] = macd.macd_signal()
    feat["macd_diff"] = macd.macd_diff()

    # Bollinger bands position
    bb = ta.volatility.BollingerBands(close, window=20)
    feat["bb_pband"] = bb.bollinger_pband()
    feat["bb_wband"] = bb.bollinger_wband()

    # Volume features
    if "volume" in df.columns:
        feat["vol_ratio_20"] = df["volume"] / df["volume"].rolling(20).mean()
        feat["obv"] = ta.volume.OnBalanceVolumeIndicator(close, df["volume"]).on_balance_volume()

    # Relative strength vs benchmark
    if benchmark is not None:
        bm_aligned = benchmark["close"].reindex(df.index, method="ffill")
        bm_ret = log_returns(bm_aligned).fillna(0)
        feat["rel_strength_63d"] = (
            close.pct_change(63) - bm_aligned.pct_change(63)
        )
        feat["beta_63d"] = (
            ret.rolling(63).cov(bm_ret) / bm_ret.rolling(63).var()
        )

    # Label (target) for supervised training
    feat["future_ret_5d"] = close.pct_change(5).shift(-5)
    feat["label"] = 1  # default HOLD
    feat.loc[feat["future_ret_5d"] > 0.01, "label"] = 2   # BUY
    feat.loc[feat["future_ret_5d"] < -0.01, "label"] = 0  # SELL

    return feat.dropna()


# ── Current Trend Agent features (short-horizon, 5–20 days lookback) ─────────

def build_trend_features(df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
    """
    C_t: short-horizon momentum, volume imbalance, short-term volatility,
    linear slope of recent price, RSI, rate-of-change.
    """
    feat = pd.DataFrame(index=df.index)
    close = df["close"]
    high = df["high"]
    low = df["low"]
    ret = log_returns(close).fillna(0)

    # Short-term momentum
    for d in [1, 3, 5, 10]:
        feat[f"stm_{d}d"] = close.pct_change(d)

    # Short-term volatility
    feat["svol_5d"] = rolling_volatility(ret, 5)
    feat["svol_10d"] = rolling_volatility(ret, 10)

    # Linear slope over recent window
    def _slope(series: pd.Series, w: int) -> pd.Series:
        slopes = []
        for i in range(len(series)):
            if i < w:
                slopes.append(np.nan)
            else:
                y = series.iloc[i - w: i].values
                x = np.arange(w)
                slope = np.polyfit(x, y, 1)[0]
                slopes.append(slope)
        return pd.Series(slopes, index=series.index)

    feat["price_slope_5d"] = _slope(close, 5)
    feat["price_slope_10d"] = _slope(close, 10)

    # Volume imbalance
    if "volume" in df.columns:
        vol = df["volume"]
        feat["vol_imbalance_5d"] = (
            vol.rolling(5).sum() / vol.rolling(20).sum()
        )
        feat["vol_spike"] = vol / vol.rolling(10).mean()

    # ATR — Average True Range
    feat["atr_7d"] = ta.volatility.AverageTrueRange(high, low, close, window=7).average_true_range()
    feat["atr_14d"] = ta.volatility.AverageTrueRange(high, low, close, window=14).average_true_range()

    # Short RSI
    feat["rsi_7"] = ta.momentum.RSIIndicator(close, window=7).rsi()

    # Stochastic
    stoch = ta.momentum.StochasticOscillator(high, low, close, window=5)
    feat["stoch_k"] = stoch.stoch()
    feat["stoch_d"] = stoch.stoch_signal()

    # Rate of change
    feat["roc_3"] = ta.momentum.ROCIndicator(close, window=3).roc()
    feat["roc_5"] = ta.momentum.ROCIndicator(close, window=5).roc()

    # Williams %R
    feat["williams_r"] = ta.momentum.WilliamsRIndicator(high, low, close, lbp=10).williams_r()

    # Label (target)
    feat["future_ret_5d"] = close.pct_change(5).shift(-5)
    feat["label"] = 1  # HOLD
    feat.loc[feat["future_ret_5d"] > 0.01, "label"] = 2   # BUY
    feat.loc[feat["future_ret_5d"] < -0.01, "label"] = 0  # SELL

    return feat.dropna()


# ── Scaler ────────────────────────────────────────────────────────────────────

def scale_features(
    df: pd.DataFrame,
    exclude_cols: list = None,
    scaler: RobustScaler = None,
) -> Tuple[pd.DataFrame, RobustScaler]:
    """
    Apply robust IQR scaling (paper Section IV-B).
    Returns scaled DataFrame and the fitted scaler.
    """
    exclude_cols = exclude_cols or ["label", "future_ret_5d"]
    feature_cols = [c for c in df.columns if c not in exclude_cols]

    if scaler is None:
        scaler = RobustScaler()
        scaled = scaler.fit_transform(df[feature_cols])
    else:
        scaled = scaler.transform(df[feature_cols])

    result = pd.DataFrame(scaled, columns=feature_cols, index=df.index)
    for col in exclude_cols:
        if col in df.columns:
            result[col] = df[col].values

    return result, scaler
