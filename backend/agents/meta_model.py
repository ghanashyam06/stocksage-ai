"""
Meta-Model Decision Fusion (Section IV-E of the paper).

The Meta-Model is the real novelty.
It is a compact fusion function f_θ that takes the four agent outputs
(s_H, c_H, s_C, c_C) — plus optional market-regime features —
and returns a probability distribution over {BUY, HOLD, SELL}.

Primary: Gradient-Boosted Decision Trees (XGBoost)
Alt:     Shallow Feed-Forward Network (for ablation)

Decision rule (Section IV-F):
  BUY  when p(BUY)  - p(SELL) > τ_buy
  SELL when p(SELL) - p(BUY)  > τ_sell
  HOLD otherwise
"""
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.preprocessing import RobustScaler
from sklearn.model_selection import cross_val_score
from typing import Tuple, Optional, List
import torch
import torch.nn as nn
import joblib
import logging

logger = logging.getLogger(__name__)

LABEL_MAP = {0: "SELL", 1: "HOLD", 2: "BUY"}
LABEL_MAP_INV = {"SELL": 0, "HOLD": 1, "BUY": 2}


# ── Gradient-boosted tree fusion (primary, paper Section IV-E) ───────────────

class MetaModelGBT:
    """
    XGBoost-based meta-learner that fuses the two agents' scores and
    confidences into a final trading decision.

    Input features (4 base + optional regime):
        s_H,t  — Historical Agent directional score
        c_H,t  — Historical Agent confidence
        s_C,t  — Current Trend Agent directional score
        c_C,t  — Current Trend Agent confidence
        (optional) realized_vol, s_H*c_H, s_C*c_C, agreement
    """

    def __init__(
        self,
        tau_buy: float = 0.10,
        tau_sell: float = 0.10,
        n_estimators: int = 300,
        max_depth: int = 4,
        learning_rate: float = 0.05,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
    ):
        self.tau_buy = tau_buy
        self.tau_sell = tau_sell
        self.model = xgb.XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            colsample_bytree=colsample_bytree,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
        )
        self.scaler = RobustScaler()
        self.fitted = False

    def _build_meta_features(
        self,
        s_h: np.ndarray,
        c_h: np.ndarray,
        s_c: np.ndarray,
        c_c: np.ndarray,
        regime_vol: np.ndarray = None,
    ) -> np.ndarray:
        """Construct meta-feature matrix from agent outputs."""
        base = np.stack([s_h, c_h, s_c, c_c], axis=1)

        # Interaction terms
        interaction = np.stack([
            s_h * c_h,                      # weighted historical signal
            s_c * c_c,                      # weighted trend signal
            (s_h + s_c) / 2,               # average score
            np.abs(s_h - s_c),             # disagreement magnitude
            np.sign(s_h) == np.sign(s_c),  # directional agreement (bool)
            (c_h + c_c) / 2,               # mean confidence
            np.minimum(c_h, c_c),          # joint-low-confidence signal
        ], axis=1).astype(np.float32)

        parts = [base, interaction]
        if regime_vol is not None:
            parts.append(regime_vol.reshape(-1, 1))

        return np.hstack(parts).astype(np.float32)

    def fit(
        self,
        s_h: np.ndarray,
        c_h: np.ndarray,
        s_c: np.ndarray,
        c_c: np.ndarray,
        labels: np.ndarray,
        regime_vol: np.ndarray = None,
        eval_set: Tuple = None,
    ) -> dict:
        X = self._build_meta_features(s_h, c_h, s_c, c_c, regime_vol)
        X_scaled = self.scaler.fit_transform(X)

        self.model.fit(X_scaled, labels, verbose=False)
        self.fitted = True

        preds = self.model.predict(X_scaled)
        train_acc = (preds == labels).mean()
        return {"train_accuracy": float(train_acc)}

    def predict_proba(
        self,
        s_h: float,
        c_h: float,
        s_c: float,
        c_c: float,
        regime_vol: float = None,
    ) -> np.ndarray:
        """Return probability distribution [p_SELL, p_HOLD, p_BUY]."""
        if not self.fitted:
            raise RuntimeError("MetaModel not fitted. Call fit() first.")
        rv = np.array([regime_vol]) if regime_vol is not None else None
        X = self._build_meta_features(
            np.array([s_h]), np.array([c_h]),
            np.array([s_c]), np.array([c_c]),
            rv,
        )
        X_scaled = self.scaler.transform(X)
        probs = self.model.predict_proba(X_scaled)[0]  # shape (3,)
        return probs

    def decide(
        self,
        s_h: float,
        c_h: float,
        s_c: float,
        c_c: float,
        regime_vol: float = None,
    ) -> Tuple[str, float, float, np.ndarray]:
        """
        Apply the dead-band decision rule from Section IV-F.

        Returns:
            action:     "BUY" | "HOLD" | "SELL"
            confidence: overall confidence of the decision
            margin:     |p_best - p_second|
            probs:      full probability array [p_SELL, p_HOLD, p_BUY]
        """
        probs = self.predict_proba(s_h, c_h, s_c, c_c, regime_vol)
        p_sell, p_hold, p_buy = probs[0], probs[1], probs[2]

        if p_buy - p_sell > self.tau_buy:
            action = "BUY"
        elif p_sell - p_buy > self.tau_sell:
            action = "SELL"
        else:
            action = "HOLD"

        confidence = float(probs.max())
        sorted_p = np.sort(probs)[::-1]
        margin = float(sorted_p[0] - sorted_p[1])

        return action, confidence, margin, probs

    def get_feature_importance(self) -> dict:
        feature_names = [
            "s_H", "c_H", "s_C", "c_C",
            "s_H*c_H", "s_C*c_C", "avg_score",
            "disagreement", "direction_agree", "mean_conf", "min_conf",
        ]
        scores = self.model.feature_importances_
        return dict(zip(feature_names[:len(scores)], scores.tolist()))

    def save(self, path: str):
        import os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.model.save_model(path + "_xgb.json")
        joblib.dump(
            {"scaler": self.scaler, "tau_buy": self.tau_buy, "tau_sell": self.tau_sell},
            path + "_meta.pkl",
        )

    def load(self, path: str):
        meta = joblib.load(path + "_meta.pkl")
        self.scaler = meta["scaler"]
        self.tau_buy = meta["tau_buy"]
        self.tau_sell = meta["tau_sell"]
        self.model = xgb.XGBClassifier()
        self.model.load_model(path + "_xgb.json")
        self.fitted = True


# ── Shallow NN fusion (ablation alternative) ──────────────────────────────────

class MetaModelNN(nn.Module):
    """
    2-layer × 16-unit feed-forward network with softmax output.
    Used for the ablation study (Table VII of the paper).
    """

    def __init__(self, input_size: int = 11, dropout: float = 0.2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_size, 16),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(16, 16),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(16, 3),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)
