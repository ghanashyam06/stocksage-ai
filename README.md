# StockSage AI

**Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis**

Based on the IEEE paper by S. Lingaiah, Kodekandla Ghanashyam, Mamidi Rajashekar Harshit, Bhukya Nagaraju — MLR Institute of Technology, Hyderabad.

---

## Architecture

```
Market Data (NSE/BSE via yfinance)
        │
        ▼
  Feature Engineering
  ┌─────────────────┐    ┌──────────────────┐
  │ Historical Agent│    │  Trend Agent      │
  │  2-layer GRU    │    │  1-layer GRU      │
  │  180-day window │    │  10-day window    │
  │  s_H, c_H       │    │  s_C, c_C         │
  └────────┬────────┘    └────────┬──────────┘
           └───────────┬──────────┘
                       ▼
              Meta-Model Fusion
            (Gradient-Boosted Trees)
                       │
                       ▼
              BUY / HOLD / SELL
                       │
              Backtesting Engine
                       │
              Dual Evaluation
         (ML metrics + Finance metrics)
```

## Quick Start

### 1. Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your Supabase credentials

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/api/docs

### 2. Supabase Setup

1. Create a project at https://supabase.com
2. Go to SQL Editor and run the contents of `supabase_schema.sql`
3. Copy your project URL and anon key into `backend/.env`

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:3000

---

## Project Structure

```
stocksage-ai/
├── backend/
│   ├── agents/
│   │   ├── historical_agent.py   # Agent 1: Long-horizon GRU
│   │   ├── trend_agent.py        # Agent 2: Short-horizon GRU
│   │   └── meta_model.py         # Agent 3: GBT fusion
│   ├── models/
│   │   ├── pipeline.py           # Orchestrator
│   │   └── backtester.py         # Simulation + evaluation
│   ├── utils/
│   │   ├── data_fetcher.py       # yfinance wrapper
│   │   ├── feature_engineering.py# H_t and C_t feature sets
│   │   └── database.py           # Supabase client
│   ├── api/
│   │   └── routes.py             # FastAPI endpoints
│   ├── config.py
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/                # Dashboard, Predict, Backtest, Watchlist
│       ├── components/           # AgentCard, MetaModelCard, PriceChart...
│       └── utils/                # API client, formatters
└── supabase_schema.sql
```

## Key API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/predict/{ticker}` | Run three-model prediction |
| POST | `/api/train` | Train models for a ticker |
| GET | `/api/backtest/{ticker}` | Walk-forward backtest |
| GET | `/api/stocks/ohlcv/{ticker}` | Price chart data |
| GET | `/api/watchlist` | Get watchlist |
| POST | `/api/watchlist` | Add to watchlist |

## Model Hyperparameters (from paper Table IV)

| Component | Architecture | Key params |
|-----------|-------------|------------|
| Historical Agent | 2-layer GRU, 64 units | window=180d, dropout=0.2 |
| Trend Agent | 1-layer GRU, 32 units | window=10d, dropout=0.3 |
| Meta-Model | Gradient-Boosted Trees | depth=4, 300 trees, lr=0.05 |

## NSE/BSE Tickers

Add `.NS` for NSE stocks (e.g., `RELIANCE.NS`, `TCS.NS`)
Add `.BO` for BSE stocks (e.g., `RELIANCE.BO`)

---

*For educational and research purposes only. Not financial advice.*
