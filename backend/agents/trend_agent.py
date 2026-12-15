"""
Current Market Trend Agent (Section IV-D of the paper).

Architecture: 1-layer GRU (32 units), 10-day window, dropout=0.3
Lighter build is deliberate — short-horizon dynamics are noisier.
Regularized harder with dropout + L2 penalty.
Output: directional score s_C,t ∈ [-1, 1] and confidence c_C,t ∈ [0, 1]
"""
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class TrendAgentGRU(nn.Module):
    """
    Lighter 1-layer GRU with the same dual-output head as the Historical Agent,
    but smaller capacity and heavier regularization.
    """

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 32,
        dropout: float = 0.3,
        num_classes: int = 3,
    ):
        super().__init__()
        self.gru = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=1,
            batch_first=True,
        )
        self.dropout = nn.Dropout(dropout)

        self.classifier = nn.Sequential(
            nn.Linear(hidden_size, 16),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(16, num_classes),
        )
        self.confidence_head = nn.Sequential(
            nn.Linear(hidden_size, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Sigmoid(),
        )
        self.score_head = nn.Sequential(
            nn.Linear(hidden_size, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Tanh(),
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        gru_out, _ = self.gru(x)
        last_hidden = self.dropout(gru_out[:, -1, :])
        logits = self.classifier(last_hidden)
        score = self.score_head(last_hidden)
        confidence = self.confidence_head(last_hidden)
        return logits, score, confidence


class TrendAgent:
    """
    Wrapper for the Current Market Trend Agent.
    Uses an L2 weight-decay penalty and is retrained more frequently
    to handle concept drift in short-horizon signals.
    """

    def __init__(
        self,
        window: int = 10,
        hidden_size: int = 32,
        dropout: float = 0.3,
        lr: float = 1e-3,
        l2: float = 1e-4,
        device: str = None,
    ):
        self.window = window
        self.lr = lr
        self.l2 = l2
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.scaler: Optional[RobustScaler] = None
        self.model: Optional[TrendAgentGRU] = None
        self.feature_cols: list = []
        self.hidden_size = hidden_size
        self.dropout = dropout

    def _build_sequences(
        self, features: np.ndarray, labels: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        X, y = [], []
        for i in range(self.window, len(features)):
            X.append(features[i - self.window: i])
            y.append(labels[i])
        return np.array(X, dtype=np.float32), np.array(y, dtype=np.int64)

    def fit(
        self,
        df_features: pd.DataFrame,
        epochs: int = 60,
        batch_size: int = 32,
        patience: int = 10,
    ) -> dict:
        label_col = "label"
        exclude = [label_col, "future_ret_5d"]
        self.feature_cols = [c for c in df_features.columns if c not in exclude]

        X_raw = df_features[self.feature_cols].values
        y_raw = df_features[label_col].values

        self.scaler = RobustScaler()
        X_scaled = self.scaler.fit_transform(X_raw)
        X_seq, y_seq = self._build_sequences(X_scaled, y_raw)

        split = int(0.8 * len(X_seq))
        X_train, X_val = X_seq[:split], X_seq[split:]
        y_train, y_val = y_seq[:split], y_seq[split:]

        self.model = TrendAgentGRU(
            input_size=len(self.feature_cols),
            hidden_size=self.hidden_size,
            dropout=self.dropout,
        ).to(self.device)

        ce_loss = nn.CrossEntropyLoss()
        # L2 via weight_decay (paper Section IV-D)
        optimizer = torch.optim.Adam(
            self.model.parameters(), lr=self.lr, weight_decay=self.l2
        )
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

        best_val_loss = float("inf")
        patience_counter = 0
        best_state = None
        history = {"train_loss": [], "val_loss": [], "val_acc": []}

        for epoch in range(epochs):
            self.model.train()
            indices = np.random.permutation(len(X_train))
            epoch_loss = 0

            for start in range(0, len(X_train), batch_size):
                batch_idx = indices[start: start + batch_size]
                xb = torch.tensor(X_train[batch_idx]).to(self.device)
                yb = torch.tensor(y_train[batch_idx]).to(self.device)

                optimizer.zero_grad()
                logits, score, conf = self.model(xb)
                dir_loss = ce_loss(logits, yb)

                # Heavier confidence calibration loss for trend agent
                pred_class = logits.argmax(dim=1)
                correct = (pred_class == yb).float()
                cal_loss = torch.mean((1 - correct) * conf.squeeze() ** 2)

                loss = dir_loss + 0.5 * cal_loss
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                optimizer.step()
                epoch_loss += loss.item()

            scheduler.step()

            self.model.eval()
            with torch.no_grad():
                xv = torch.tensor(X_val).to(self.device)
                yv = torch.tensor(y_val).to(self.device)
                logits_v, _, _ = self.model(xv)
                val_loss = ce_loss(logits_v, yv).item()
                val_acc = (logits_v.argmax(1) == yv).float().mean().item()

            history["train_loss"].append(epoch_loss / max(1, len(X_train) // batch_size))
            history["val_loss"].append(val_loss)
            history["val_acc"].append(val_acc)

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state = {k: v.clone() for k, v in self.model.state_dict().items()}
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    break

        if best_state:
            self.model.load_state_dict(best_state)
        return history

    def predict(self, df_features: pd.DataFrame) -> Tuple[float, float, int, list]:
        if self.model is None or self.scaler is None:
            raise RuntimeError("Model not trained. Call fit() first.")

        cols = [c for c in self.feature_cols if c in df_features.columns]
        X_raw = df_features[cols].values
        X_scaled = self.scaler.transform(X_raw)

        if len(X_scaled) < self.window:
            raise ValueError(f"Need at least {self.window} rows; got {len(X_scaled)}")

        seq = X_scaled[-self.window:]
        x = torch.tensor(seq[np.newaxis, :, :], dtype=torch.float32).to(self.device)

        self.model.eval()
        with torch.no_grad():
            logits, score, conf = self.model(x)
            probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
            pred_class = int(probs.argmax())
            score_val = float(score.cpu().numpy()[0, 0])
            conf_val = float(conf.cpu().numpy()[0, 0])

        return score_val, conf_val, pred_class, probs.tolist()

    def save(self, path: str):
        import joblib, os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save(self.model.state_dict(), path + "_model.pt")
        joblib.dump(
            {"scaler": self.scaler, "feature_cols": self.feature_cols,
             "window": self.window, "hidden_size": self.hidden_size,
             "dropout": self.dropout},
            path + "_meta.pkl",
        )

    def load(self, path: str):
        import joblib
        meta = joblib.load(path + "_meta.pkl")
        self.scaler = meta["scaler"]
        self.feature_cols = meta["feature_cols"]
        self.window = meta["window"]
        self.hidden_size = meta["hidden_size"]
        self.dropout = meta["dropout"]

        self.model = TrendAgentGRU(
            input_size=len(self.feature_cols),
            hidden_size=self.hidden_size,
            dropout=self.dropout,
        ).to(self.device)
        self.model.load_state_dict(torch.load(path + "_model.pt", map_location=self.device))
