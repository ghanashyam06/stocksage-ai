"""
Full trading pipeline orchestrator.
Ties together data fetching → feature engineering → agent predictions → meta-model fusion.

Walk-forward protocol (paper Section IV-H):
  Training:   Jan 2015 – Dec 2021  (or 70% of available data)
  Validation: next 10%
  Test (OOS): final 20% — touched once at the very end
"""
import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple
import logging

from utils.data_fetcher import fetch_ohlcv, fetch_benchmark, get_stock_info
from utils.feature_engineering import (
    build_historical_features,
    build_trend_features,
    scale_features,
)
from agents.historical_agent import HistoricalAgent
from agents.trend_agent import TrendAgent
from agents.meta_model import MetaModelGBT

logger = logging.getLogger(__name__)

# On Render, models are stored on a persistent disk mounted at /opt/render/project/src/saved_models
# Locally, they go into backend/saved_models
# The env var MODEL_DIR overrides both
_default_model_dir = os.path.join(os.path.dirname(__file__), "..", "saved_models")
MODEL_DIR = os.getenv("MODEL_DIR", _default_model_dir)
os.makedirs(MODEL_DIR, exist_ok=True)


class StockSagePipeline:
    """
    End-to-end pipeline for a single ticker.
    Instantiating with a ticker trains (or loads) all three models,
    then exposes a `.predict()` method for live inference.
    """

    def __init__(self, ticker: str, force_retrain: bool = False):
        self.ticker = ticker
        self.safe_name = ticker.replace(".", "_").replace("^", "")
        self.force_retrain = force_retrain

        self.hist_agent = HistoricalAgent()
        self.trend_agent = TrendAgent()
        self.meta_model = MetaModelGBT()

        self._df_ohlcv: Optional[pd.DataFrame] = None
        self._benchmark: Optional[pd.DataFrame] = None
        self._hist_features: Optional[pd.DataFrame] = None
        self._trend_features: Optional[pd.DataFrame] = None

    # ── Model persistence paths ───────────────────────────────────────────────

    def _hist_path(self):
        return os.path.join(MODEL_DIR, f"{self.safe_name}_hist")

    def _trend_path(self):
        return os.path.join(MODEL_DIR, f"{self.safe_name}_trend")

    def _meta_path(self):
        return os.path.join(MODEL_DIR, f"{self.safe_name}_meta")

    def _models_exist(self) -> bool:
        return (
            os.path.exists(self._hist_path() + "_model.pt")
            and os.path.exists(self._trend_path() + "_model.pt")
            and os.path.exists(self._meta_path() + "_xgb.json")
        )

    def _try_restore_from_db(self) -> bool:
        """Download model files from Supabase if available. Returns True on success."""
        try:
            from utils.model_store import download_models
            ok = download_models(self.ticker)
            if ok:
                logger.info(f"Restored {self.ticker} models from Supabase")
            return ok
        except Exception as e:
            logger.warning(f"Could not restore {self.ticker} from Supabase: {e}")
            return False

    def _upload_to_db(self):
        """Upload model files to Supabase after training."""
        try:
            from utils.model_store import upload_models
            upload_models(self.ticker)
        except Exception as e:
            logger.warning(f"Could not upload {self.ticker} to Supabase: {e}")

    # ── Data loading ──────────────────────────────────────────────────────────

    def load_data(self, period_years: int = 7):
        logger.info(f"Fetching OHLCV data for {self.ticker}…")
        self._df_ohlcv = fetch_ohlcv(self.ticker, period_years=period_years)
        self._benchmark = fetch_benchmark(period_years=period_years)
        logger.info(f"Loaded {len(self._df_ohlcv)} rows for {self.ticker}")

    # ── Feature engineering ───────────────────────────────────────────────────

    def engineer_features(self):
        if self._df_ohlcv is None:
            self.load_data()
        logger.info("Building feature sets…")
        self._hist_features = build_historical_features(
            self._df_ohlcv, self._benchmark
        )
        self._trend_features = build_trend_features(self._df_ohlcv)

    # ── Training ──────────────────────────────────────────────────────────────

    def train(self, epochs_hist: int = 50, epochs_trend: int = 60) -> Dict:
        if self._hist_features is None:
            self.engineer_features()

        logger.info("Training Historical Analysis Agent…")
        hist_history = self.hist_agent.fit(self._hist_features, epochs=epochs_hist)

        logger.info("Training Current Trend Agent…")
        trend_history = self.trend_agent.fit(self._trend_features, epochs=epochs_trend)

        # ── Gather meta-training data ──────────────────────────────────────
        # Collect per-step (s_H, c_H, s_C, c_C) on the full training set
        # by running the trained agents in sequence.
        logger.info("Building meta-model training set…")
        meta_data = self._collect_meta_data()

        # Align regime vol
        ret = np.log(self._df_ohlcv["close"] / self._df_ohlcv["close"].shift(1)).fillna(0)
        regime_vol = ret.rolling(21).std().values * np.sqrt(252)

        logger.info("Training Meta-Model (GBT)…")
        # Align lengths
        min_len = min(len(meta_data["s_h"]), len(meta_data["labels"]))
        meta_result = self.meta_model.fit(
            s_h=meta_data["s_h"][:min_len],
            c_h=meta_data["c_h"][:min_len],
            s_c=meta_data["s_c"][:min_len],
            c_c=meta_data["c_c"][:min_len],
            labels=meta_data["labels"][:min_len],
            regime_vol=regime_vol[-min_len:],
        )

        # Save all models to disk
        self.hist_agent.save(self._hist_path())
        self.trend_agent.save(self._trend_path())
        self.meta_model.save(self._meta_path())

        # Upload to Supabase so models survive container restarts
        self._upload_to_db()

        return {
            "hist_final_val_acc": hist_history["val_acc"][-1],
            "trend_final_val_acc": trend_history["val_acc"][-1],
            "meta_train_acc": meta_result["train_accuracy"],
        }

    def _collect_meta_data(self) -> Dict:
        """
        Run each trained agent over the full dataset to collect
        (score, confidence) pairs for meta-model training.
        Uses rolling inference with minimum window offset.
        """
        exclude = ["label", "future_ret_5d"]

        # Historical agent
        hist_cols = [c for c in self.hist_agent.feature_cols if c in self._hist_features.columns]
        h_raw = self._hist_features[hist_cols].values
        h_scaled = self.hist_agent.scaler.transform(h_raw)

        # Trend agent
        trend_cols = [c for c in self.trend_agent.feature_cols if c in self._trend_features.columns]
        t_raw = self._trend_features[trend_cols].values
        t_scaled = self.trend_agent.scaler.transform(t_raw)

        # Build sequences
        hw, tw = self.hist_agent.window, self.trend_agent.window
        import torch

        s_h_list, c_h_list, s_c_list, c_c_list, labels_list = [], [], [], [], []

        # Common index range
        hist_start = hw
        trend_start = tw
        total = min(len(h_scaled) - hw, len(t_scaled) - tw)

        self.hist_agent.model.eval()
        self.trend_agent.model.eval()
        device_h = self.hist_agent.device
        device_t = self.trend_agent.device

        with torch.no_grad():
            for i in range(total):
                h_seq = h_scaled[i: i + hw]
                t_seq = t_scaled[i: i + tw]

                xh = torch.tensor(h_seq[np.newaxis], dtype=torch.float32).to(device_h)
                xt = torch.tensor(t_seq[np.newaxis], dtype=torch.float32).to(device_t)

                _, sh, ch = self.hist_agent.model(xh)
                _, sc, cc = self.trend_agent.model(xt)

                s_h_list.append(float(sh.cpu()))
                c_h_list.append(float(ch.cpu()))
                s_c_list.append(float(sc.cpu()))
                c_c_list.append(float(cc.cpu()))

        # Labels from hist_features (aligned to end of sequence)
        labels = self._hist_features["label"].values[hw: hw + total]

        return {
            "s_h": np.array(s_h_list),
            "c_h": np.array(c_h_list),
            "s_c": np.array(s_c_list),
            "c_c": np.array(c_c_list),
            "labels": labels[:total],
        }

    # ── Load saved models ─────────────────────────────────────────────────────

    def load(self):
        logger.info(f"Loading saved models for {self.ticker}…")
        self.hist_agent.load(self._hist_path())
        self.trend_agent.load(self._trend_path())
        self.meta_model.load(self._meta_path())

    # ── Inference ─────────────────────────────────────────────────────────────

    def predict(self, ticker: str = None) -> Dict:
        """
        Run the full three-model pipeline on the most recent market data.
        Returns a comprehensive prediction dict for the frontend.
        """
        if ticker and ticker != self.ticker:
            self.ticker = ticker
            self.safe_name = ticker.replace(".", "_").replace("^", "")

        # Load fresh data for inference (last 300 days is enough)
        df = fetch_ohlcv(self.ticker, period_years=2)
        benchmark = fetch_benchmark(period_years=2)

        hist_feat = build_historical_features(df, benchmark)
        trend_feat = build_trend_features(df)

        # Agent predictions
        s_h, c_h, pred_h, probs_h = self.hist_agent.predict(hist_feat)
        s_c, c_c, pred_c, probs_c = self.trend_agent.predict(trend_feat)

        # Regime vol (last 21-day realized vol)
        ret = np.log(df["close"] / df["close"].shift(1)).fillna(0)
        regime_vol = float(ret.iloc[-21:].std() * np.sqrt(252))

        # Meta-model fusion
        action, meta_conf, margin, meta_probs = self.meta_model.decide(
            s_h, c_h, s_c, c_c, regime_vol
        )

        # Risk signals
        recent_dd = float(
            (df["close"].iloc[-1] - df["close"].iloc[-63:].max())
            / df["close"].iloc[-63:].max()
        )
        price_now = float(df["close"].iloc[-1])
        price_prev = float(df["close"].iloc[-2])
        price_change_pct = (price_now - price_prev) / price_prev * 100

        return {
            "ticker": self.ticker,
            "timestamp": datetime.now().isoformat(),
            "current_price": round(price_now, 2),
            "price_change_pct": round(price_change_pct, 3),

            # Historical Agent
            "historical_agent": {
                "directional_score": round(s_h, 4),
                "confidence": round(c_h, 4),
                "prediction": ["SELL", "HOLD", "BUY"][pred_h],
                "probabilities": {
                    "SELL": round(probs_h[0], 4),
                    "HOLD": round(probs_h[1], 4),
                    "BUY": round(probs_h[2], 4),
                },
            },

            # Current Trend Agent
            "trend_agent": {
                "directional_score": round(s_c, 4),
                "confidence": round(c_c, 4),
                "prediction": ["SELL", "HOLD", "BUY"][pred_c],
                "probabilities": {
                    "SELL": round(probs_c[0], 4),
                    "HOLD": round(probs_c[1], 4),
                    "BUY": round(probs_c[2], 4),
                },
            },

            # Meta-Model Fusion (final decision)
            "meta_model": {
                "action": action,
                "confidence": round(meta_conf, 4),
                "decision_margin": round(margin, 4),
                "probabilities": {
                    "SELL": round(float(meta_probs[0]), 4),
                    "HOLD": round(float(meta_probs[1]), 4),
                    "BUY": round(float(meta_probs[2]), 4),
                },
            },

            # Risk signals
            "risk": {
                "regime_volatility": round(regime_vol, 4),
                "drawdown_63d": round(recent_dd, 4),
                "agents_agree": ["SELL", "HOLD", "BUY"][pred_h] == ["SELL", "HOLD", "BUY"][pred_c],
            },

            # Feature importance from Meta-Model
            "feature_importance": self.meta_model.get_feature_importance(),
        }

    # ── Ensure trained / loaded ───────────────────────────────────────────────

    def ensure_ready(self):
        """
        Load models if they exist on disk.
        If not on disk, try to restore from Supabase (persists across restarts).
        If not in Supabase either, train from scratch and upload to Supabase.
        """
        if self._models_exist() and not self.force_retrain:
            self.load()
            return

        # Try restoring from Supabase before retraining
        if not self.force_retrain and self._try_restore_from_db():
            if self._models_exist():
                self.load()
                return

        # Full retrain
        self.load_data()
        self.engineer_features()
        self.train()
        # Upload freshly trained models to Supabase for future restarts
        self._upload_to_db()
