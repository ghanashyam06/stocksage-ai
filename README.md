# StockSage AI

**A Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis**

> IEEE Paper Implementation — MLR Institute of Technology, Hyderabad
> Authors: S. Lingaiah · Kodekandla Ghanashyam · Mamidi Rajashekar Harshit · Bhukya Nagaraju

---

## 📄 Documentation

| File | Description |
|------|-------------|
| [`StockSage_AI_Project_Documentation.docx`](./StockSage_AI_Project_Documentation.docx) | Full project report (62 KB) — Times New Roman, 16 sections, 30 tables |
| [`PROJECT_DOCUMENTATION.md`](./PROJECT_DOCUMENTATION.md) | Markdown version of the documentation |

---

## 🏗️ Architecture

```
Market Data (NSE/BSE via Yahoo Finance — yfinance)
        │
        ▼
  Feature Engineering (pandas + ta-lib + scikit-learn)
  ┌─────────────────┐    ┌──────────────────┐
  │ HISTORICAL AGENT│    │   TREND AGENT     │
  │  2-layer GRU    │    │   1-layer GRU     │
  │  180-day window │    │   10-day window   │
  │  s_H, c_H       │    │   s_C, c_C        │
  └────────┬────────┘    └────────┬──────────┘
           └──────────┬───────────┘
                      ▼
           META-MODEL FUSION
         (XGBoost — 300 trees)
                      │
              BUY / HOLD / SELL
                      │
            Backtesting Engine
                      │
           Dual Evaluation Protocol
     (ML metrics + Finance metrics)
```

---

## 🛠️ Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Deep Learning | PyTorch GRU | 2.15 (CPU) |
| Meta-Model | XGBoost | 3.4.1 |
| Data Source | yfinance (Yahoo Finance) | 1.8.0 |
| Technical Indicators | ta (TA-Lib Python) | 0.11.0 |
| Feature Scaling | scikit-learn RobustScaler | 1.10.0 |
| API Framework | FastAPI + Uvicorn | 0.168 / 0.57 |
| Database | Supabase (PostgreSQL) | 2.34 |
| Frontend | React + Vite | 18.2 / 5.4 |
| Styling | Tailwind CSS | 3.4 |
| Charts | Recharts | 2.10 |
| Data Processing | pandas + NumPy | 3.1 / 2.5 |

---

## 📊 Key Results (from IEEE Paper — 20 US Equities)

| Metric | Meta-Model (Ours) | Buy-and-Hold | Improvement |
|--------|------------------|--------------|-------------|
| Accuracy | **58.4%** | — | +4.2 pts vs single agent |
| Cumulative Return | **49.6%** | 31.4% | +18.2% |
| Sharpe Ratio | **1.05** | 0.61 | +72% |
| Max Drawdown | **−14.2%** | −24.8% | 10.6 pts less |
| Win Rate | **59.4%** | — | — |
| Profit Factor | **1.51** | — | — |

---

## 🗂️ Project Structure

```
stocksage-ai/
├── 📄 StockSage_AI_Project_Documentation.docx   ← Full Word report
├── 📄 PROJECT_DOCUMENTATION.md                  ← Markdown version
├── 📄 supabase_schema.sql                        ← Database schema
│
├── backend/
│   ├── agents/
│   │   ├── historical_agent.py    # Model 1: 2-layer GRU (180-day)
│   │   ├── trend_agent.py         # Model 2: 1-layer GRU (10-day)
│   │   └── meta_model.py          # Model 3: XGBoost fusion
│   ├── models/
│   │   ├── pipeline.py            # Orchestrates all 3 models
│   │   └── backtester.py          # Walk-forward simulation + metrics
│   ├── utils/
│   │   ├── data_fetcher.py        # yfinance wrapper (NSE/BSE + live price)
│   │   ├── feature_engineering.py # H_t and C_t feature vectors
│   │   ├── database.py            # Supabase client
│   │   └── nse_symbols.py         # 100+ NSE stock lookup table
│   ├── api/
│   │   └── routes.py              # 17 FastAPI endpoints
│   ├── config.py
│   ├── main.py
│   └── requirements.txt
│
└── frontend/
    └── src/
        ├── pages/
        │   ├── Dashboard.jsx      # Live watchlist signals
        │   ├── Predict.jsx        # 3-model prediction + chart
        │   ├── Backtest.jsx       # Walk-forward simulation
        │   ├── Watchlist.jsx      # Manage stocks
        │   └── HowItWorks.jsx     # Architecture explained
        ├── components/
        │   ├── AgentCard.jsx      # Historical/Trend agent output
        │   ├── MetaModelCard.jsx  # Fusion result
        │   ├── PriceChart.jsx     # OHLCV chart
        │   └── StockSearchBar.jsx # Typeahead search
        └── utils/
            ├── api.js             # Axios API calls
            └── format.js          # INR formatting, date helpers
```

---

## 🚀 Quick Start (Local)

### Prerequisites
- Python 3.12
- Node.js 20.x
- Supabase account (free tier)

### 1. Clone
```bash
git clone https://github.com/ghanashyam06/stocksage-ai.git
cd stocksage-ai
```

### 2. Backend setup
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Supabase URL and keys
```

### 3. Database setup
Run `supabase_schema.sql` in your Supabase SQL Editor (creates 4 tables + RLS policies).

### 4. Start backend
```bash
# From backend/ directory
uvicorn main:app --reload --port 8000
# API docs: http://localhost:8000/api/docs
```

### 5. Frontend setup
```bash
cd ../frontend
npm install
npm run dev
# App: http://localhost:3000
```

### 6. Train your first model
In the app, search for any NSE stock (e.g. `TCS.NS`) → click **Train Now**.
Training takes ~2–3 minutes. After that, predictions are instant on every Refresh.

---

## 🔑 Backend API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/quote/{ticker}` | Live intraday price |
| GET | `/api/predict/{ticker}` | Full 3-model prediction |
| POST | `/api/train` | Train models for a ticker |
| GET | `/api/train/status/{ticker}` | Check if models are trained |
| GET | `/api/backtest/{ticker}` | Walk-forward backtest |
| GET | `/api/stocks/search?q=` | Search by name or symbol |
| GET | `/api/stocks/suggestions?q=` | Typeahead suggestions |
| GET | `/api/stocks/ohlcv/{ticker}` | Price chart data |
| GET | `/api/watchlist` | Get watchlist |
| POST | `/api/watchlist` | Add to watchlist |
| DELETE | `/api/watchlist/{ticker}` | Remove from watchlist |

---

## 🔢 Model Hyperparameters (Table IV from Paper)

| Component | Architecture | Key Parameters |
|-----------|-------------|----------------|
| Historical Agent | 2-layer GRU | window=180d, units=64, dropout=0.2, lr=1e-3 |
| Trend Agent | 1-layer GRU | window=10d, units=32, dropout=0.3, lr=1e-3 |
| Meta-Model | Gradient-Boosted Trees | depth=4, trees=300, lr=0.05 |
| Transaction cost | — | 0.1% per trade |

---

## 📈 NSE / BSE Tickers

| Exchange | Format | Example |
|----------|--------|---------|
| NSE | `SYMBOL.NS` | `TCS.NS`, `RELIANCE.NS`, `INFY.NS` |
| BSE | `SYMBOL.BO` | `TCS.BO`, `RELIANCE.BO` |
| NIFTY 50 (benchmark) | `^NSEI` | Used internally |

---

## 📋 Supabase Tables

| Table | Stores |
|-------|--------|
| `predictions` | Every BUY/HOLD/SELL signal with price, confidence, scores |
| `watchlist` | User's tracked stocks |
| `training_history` | Model training records with accuracy metrics |
| `backtest_results` | Simulation results (Sharpe, Sortino, drawdown, equity curve) |

---

## ⚠️ Disclaimer

For educational and research purposes only. Not financial advice.
The ~58% directional accuracy from the paper means the model is wrong ~42% of the time.
Past performance does not guarantee future results.

---

*GitHub: https://github.com/ghanashyam06/stocksage-ai*
