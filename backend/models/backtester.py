"""
Backtesting engine and dual evaluation protocol (Section IV-H and V-D of paper).

Runs in six stages (paper):
  historical data → model prediction → trading decision
  → simulated trade → portfolio value → performance metrics

Dual evaluation:
  1. ML classification metrics: accuracy, precision, recall, F1, directional accuracy
  2. Finance-specific risk-adjusted metrics: Sharpe, Sortino, MDD, win rate, profit factor, volatility
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import logging

logger = logging.getLogger(__name__)

TRANSACTION_COST = 0.001  # 0.1% per trade


# ── Portfolio simulation ──────────────────────────────────────────────────────

def simulate_portfolio(
    prices: pd.Series,
    actions: List[str],
    initial_capital: float = 100_000.0,
    transaction_cost: float = TRANSACTION_COST,
) -> pd.DataFrame:
    """
    Simulate the equity curve given a list of daily actions.
    Decision filled at the NEXT period's price (no look-ahead).
    Position sizing uses full capital (simplified; risk layer is separate).

    Returns a DataFrame with columns:
        date, price, action, position, cash, holdings, portfolio_value, daily_return
    """
    assert len(prices) == len(actions) + 1, (
        "prices must have one more element than actions (fill at next-day price)"
    )

    cash = initial_capital
    shares = 0.0
    records = []
    position = 0  # 0=no position, 1=long

    for i, action in enumerate(actions):
        fill_price = float(prices.iloc[i + 1])  # fill at next period's price

        if action == "BUY" and position == 0:
            cost = cash * (1 - transaction_cost)
            shares = cost / fill_price
            cash = 0.0
            position = 1
        elif action == "SELL" and position == 1:
            proceeds = shares * fill_price * (1 - transaction_cost)
            cash = proceeds
            shares = 0.0
            position = 0
        # HOLD: do nothing

        portfolio_value = cash + shares * fill_price
        records.append({
            "date": prices.index[i + 1],
            "price": fill_price,
            "action": action,
            "position": position,
            "cash": cash,
            "shares": shares,
            "portfolio_value": portfolio_value,
        })

    df = pd.DataFrame(records)
    df["daily_return"] = df["portfolio_value"].pct_change().fillna(0)
    return df


# ── Finance-specific risk metrics (Table VI of paper) ────────────────────────

def sharpe_ratio(returns: pd.Series, risk_free: float = 0.065 / 252) -> float:
    """Annualised Sharpe ratio using 6.5% risk-free (Indian T-bill approx)."""
    excess = returns - risk_free
    if excess.std() == 0:
        return 0.0
    return float(excess.mean() / excess.std() * np.sqrt(252))


def sortino_ratio(returns: pd.Series, risk_free: float = 0.065 / 252) -> float:
    """Annualised Sortino ratio (downside deviation denominator)."""
    excess = returns - risk_free
    downside = returns[returns < 0]
    if len(downside) == 0 or downside.std() == 0:
        return 0.0
    return float(excess.mean() / downside.std() * np.sqrt(252))


def max_drawdown(equity_curve: pd.Series) -> float:
    """Worst peak-to-trough decline (negative number)."""
    roll_max = equity_curve.cummax()
    dd = (equity_curve - roll_max) / roll_max
    return float(dd.min())


def win_rate(equity_curve: pd.Series) -> float:
    """Share of trading days with positive return."""
    daily_ret = equity_curve.pct_change().dropna()
    if len(daily_ret) == 0:
        return 0.0
    return float((daily_ret > 0).sum() / len(daily_ret))


def profit_factor(equity_curve: pd.Series) -> float:
    """Gross profit / gross loss. Capped at 99 to stay JSON-safe."""
    daily_ret = equity_curve.pct_change().dropna()
    gains = daily_ret[daily_ret > 0].sum()
    losses = abs(daily_ret[daily_ret < 0].sum())
    if losses == 0:
        return 99.0  # very profitable — cap instead of inf
    return float(gains / losses)


def cumulative_return(equity_curve: pd.Series) -> float:
    return float((equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1)


def annualised_volatility(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(252))


# ── ML classification metrics (Table V of paper) ─────────────────────────────

def classification_metrics(
    y_true: np.ndarray, y_pred: np.ndarray
) -> Dict[str, float]:
    label_names = ["SELL", "HOLD", "BUY"]
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
    rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)

    # Directional accuracy: fraction where sign(pred) == sign(true)
    # Map SELL=0→-1, HOLD=1→0, BUY=2→+1
    sign_map = {0: -1, 1: 0, 2: 1}
    sign_true = np.vectorize(sign_map.get)(y_true)
    sign_pred = np.vectorize(sign_map.get)(y_pred)
    dir_acc = float((sign_true == sign_pred).mean())

    return {
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1_score": round(float(f1), 4),
        "directional_accuracy": round(dir_acc, 4),
    }


def _safe(v):
    """Replace nan/inf with 0.0 so JSON serialisation never fails."""
    if v is None:
        return None
    try:
        f = float(v)
        if f != f or f == float('inf') or f == float('-inf'):
            return 0.0
        return f
    except (TypeError, ValueError):
        return v


# ── Full evaluation report ────────────────────────────────────────────────────

def evaluate(
    portfolio_df: pd.DataFrame,
    y_true: np.ndarray = None,
    y_pred: np.ndarray = None,
    initial_capital: float = 100_000.0,
    benchmark_returns: pd.Series = None,
) -> Dict:
    equity = portfolio_df["portfolio_value"]
    returns = portfolio_df["daily_return"]

    report = {
        "financial": {
            "cumulative_return_pct": _safe(round(cumulative_return(equity) * 100, 2)),
            "sharpe_ratio":          _safe(round(sharpe_ratio(returns), 3)),
            "sortino_ratio":         _safe(round(sortino_ratio(returns), 3)),
            "max_drawdown_pct":      _safe(round(max_drawdown(equity) * 100, 2)),
            "win_rate_pct":          _safe(round(win_rate(equity) * 100, 2)),
            "profit_factor":         _safe(round(profit_factor(equity), 3)),
            "annualised_volatility_pct": _safe(round(annualised_volatility(returns) * 100, 2)),
            "final_portfolio_value": _safe(round(float(equity.iloc[-1]), 2)),
            "initial_capital":       initial_capital,
        }
    }

    if y_true is not None and y_pred is not None:
        report["classification"] = classification_metrics(y_true, y_pred)

    if benchmark_returns is not None:
        bm_equity = initial_capital * (1 + benchmark_returns).cumprod()
        report["benchmark"] = {
            "cumulative_return_pct": round(cumulative_return(bm_equity) * 100, 2),
            "sharpe_ratio": round(sharpe_ratio(benchmark_returns), 3),
            "max_drawdown_pct": round(max_drawdown(bm_equity) * 100, 2),
        }

    return report
