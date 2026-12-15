"""
Historical Analysis Agent (Section IV-C of the paper).

Architecture: 2-layer GRU (64 units/layer), 180-day window, dropout=0.2
Output: directional score s_H,t ∈ [-1, 1] and confidence c_H,t ∈ [0, 1]
"""
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class HistoricalAgentGRU(nn.Module):
    """
    2-layer GRU with a dual-output head:
      - directional_score: tanh → [-1, 1]
      - confidence:        sigmoid → [0, 1]
    """

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
        num_classes: int = 3,
    ):
        super().__init__()
        self.gru = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
        )
        self.dropout = nn.Dropout(dropout)

        # Direction classification head (BUY=2, HOLD=1, SELL=0)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, num_classes),
        )

        # Confidence head (aleatoric uncertainty, paper Section IV-C)
        self.confidence_head = nn.Sequential(
            nn.Linear(hidden_size, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )

        # Directional score head
        self.score_head = nn.Sequential(
            nn.Linear(hidden_size, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Tanh(),
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Args:
            x: (batch, seq_len, input_size)
        Returns:
            logits:     (batch, num_classes)
            score:      (batch, 1) in [-1, 1]
            confidence: (batch, 1) in [0, 1]
        """
        gru_out, _ = self.gru(x)
        last_hidden = self.dropout(gru_out[:, -1, :])
        logits = self.classifier(last_hidden)
        score = self.score_head(last_hidden)
        confidence = self.confidence_head(last_hidden)
        return logits, score, confidence


class HistoricalAgent:
    """
    Wrapper that handles training, inference, and serialization for
    the Historical Analysis Agent.
    """

    def __init__(
        self,
        window: int = 180,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
        lr: float = 1e-3,
        device: str = None,
    ):
        self.window = window
        self.lr = lr
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.scaler: Optional[RobustScaler] = None
        self.model: Optional[HistoricalAgentGRU] = None
        self.feature_cols: list = []
        self.hidden_size = hidden_size
        self.num_layers = num_layers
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
        epochs: int = 50,
        batch_size: int = 32,
        patience: int = 8,
    ) -> dict:
        """Train the GRU on historical feature sequences."""
        label_col = "label"
        exclude = [label_col, "future_ret_5d"]
        self.feature_cols = [c for c in df_features.columns if c not in exclude]

        X_raw = df_features[self.feature_cols].values
        y_raw = df_features[label_col].values

        # Robust scaling
        self.scaler = RobustScaler()
        X_scaled = self.scaler.fit_transform(X_raw)

        X_seq, y_seq = self._build_sequences(X_scaled, y_raw)

        # 80/20 temporal split
        split = int(0.8 * len(X_seq))
        X_train, X_val = X_seq[:split], X_seq[split:]
        y_train, y_val = y_seq[:split], y_seq[split:]

        self.model = HistoricalAgentGRU(
            input_size=len(self.feature_cols),
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            dropout=self.dropout,
        ).to(self.device)

        # Combined loss: cross-entropy (direction) + confidence calibration
        ce_loss = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.lr)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, patience=3, factor=0.5
        )

        best_val_loss = float("inf")
        patience_counter = 0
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

                # Direction loss
                dir_loss = ce_loss(logits, yb)

                # Confidence calibration: reward correct & high-conf,
                # penalise incorrect & high-conf (aleatoric uncertainty idea)
                pred_class = logits.argmax(dim=1)
                correct = (pred_class == yb).float()
                cal_loss = torch.mean((1 - correct) * conf.squeeze() ** 2)

                loss = dir_loss + 0.3 * cal_loss
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                optimizer.step()
                epoch_loss += loss.item()

            # Validation
            self.model.eval()
            with torch.no_grad():
                xv = torch.tensor(X_val).to(self.device)
                yv = torch.tensor(y_val).to(self.device)
                logits_v, _, _ = self.model(xv)
                val_loss = ce_loss(logits_v, yv).item()
                val_acc = (logits_v.argmax(1) == yv).float().mean().item()

            scheduler.step(val_loss)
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
                    logger.info(f"Early stopping at epoch {epoch}")
                    break

        self.model.load_state_dict(best_state)
        return history

    def predict(self, df_features: pd.DataFrame) -> Tuple[float, float, int]:
        """
        Run inference on the most recent window of data.

        Returns:
            score (float): directional score in [-1, 1]
            confidence (float): reliability in [0, 1]
            predicted_class (int): 0=SELL, 1=HOLD, 2=BUY
        """
        if self.model is None or self.scaler is None:
            raise RuntimeError("Model not trained. Call fit() first.")

        exclude = ["label", "future_ret_5d"]
        cols = [c for c in self.feature_cols if c in df_features.columns]
        X_raw = df_features[cols].values
        X_scaled = self.scaler.transform(X_raw)

        if len(X_scaled) < self.window:
            raise ValueError(f"Need at least {self.window} rows; got {len(X_scaled)}")

        seq = X_scaled[-self.window:]  # most recent window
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
             "num_layers": self.num_layers, "dropout": self.dropout},
            path + "_meta.pkl",
        )

    def load(self, path: str):
        import joblib
        meta = joblib.load(path + "_meta.pkl")
        self.scaler = meta["scaler"]
        self.feature_cols = meta["feature_cols"]
        self.window = meta["window"]
        self.hidden_size = meta["hidden_size"]
        self.num_layers = meta["num_layers"]
        self.dropout = meta["dropout"]

        self.model = HistoricalAgentGRU(
            input_size=len(self.feature_cols),
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            dropout=self.dropout,
        ).to(self.device)
        self.model.load_state_dict(torch.load(path + "_model.pt", map_location=self.device))
