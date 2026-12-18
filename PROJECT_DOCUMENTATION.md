# StockSage AI — Project Documentation

**A Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis**

*MLR Institute of Technology, Hyderabad*
*Authors: S. Lingaiah, Kodekandla Ghanashyam, Mamidi Rajashekar Harshit, Bhukya Nagaraju*

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [System Architecture](#3-system-architecture)
4. [The Three Models — Deep Dive](#4-the-three-models--deep-dive)
5. [Tech Stack](#5-tech-stack)
6. [Features of the Application](#6-features-of-the-application)
7. [How to Read the Price Chart](#7-how-to-read-the-price-chart)
8. [How to Read the Backtest Results](#8-how-to-read-the-backtest-results)
9. [Key Results from the Paper](#9-key-results-from-the-paper)
10. [Understanding Your Backtest Output](#10-understanding-your-backtest-output)
11. [Existing Solutions & Comparison](#11-existing-solutions--comparison)
12. [Advantages of This Project](#12-advantages-of-this-project)
13. [Future Scope](#13-future-scope)
14. [NSE & BSE Support](#14-nse--bse-support)
15. [Disclaimer](#15-disclaimer)

---

## 1. Project Overview

StockSage AI is a full-stack intelligent stock trading signal system that implements the multi-agent meta-ensemble framework described in an IEEE research paper. The system takes a fundamentally different approach from traditional single-model trading bots by **splitting the prediction problem across time horizons** — one agent studies long-term patterns, another watches short-term momentum, and a third model fuses their outputs into a final trading decision.

The system works for any **NSE** (National Stock Exchange) or **BSE** (Bombay Stock Exchange) listed Indian stock and produces three types of signals:

| Signal | Meaning |
|--------|---------|
| 🟢 **BUY** | The fused model believes the stock is likely to go up — consider buying |
| 🔴 **SELL** | The fused model believes the stock is likely to fall — consider selling or staying out |
| 🟡 **HOLD** | The model is uncertain or the agents disagree — do nothing, wait for a clearer signal |

---

## 2. Problem Statement

Most automated trading systems rely on a **single model trained on a single time horizon**. This creates a fundamental trade-off:

- **Train on long windows** → captures structural market regimes (volatility, momentum, mean reversion) but reacts slowly to sudden regime changes
- **Train on short windows** → reacts quickly to new trends but takes losses when markets get choppy (whipsaw losses)

Additionally, concept drift — the constant change in market data distributions — means no single fixed horizon is correct at all times. Some market periods are dominated by sudden volatile moves (good for short-term signals), others reward long-term memory.

**Our solution:** Rather than picking a horizon, we let two specialised agents each have one, and train a Meta-Model fusion layer to combine their outputs into a single calibrated decision.

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Market Data                          │
│          (NSE/BSE via Yahoo Finance — OHLCV)            │
└───────────────────┬─────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│              Feature Engineering                         │
│    Log returns · IQR scaling · Technical indicators     │
└──────────────┬──────────────────┬───────────────────────┘
               │                  │
       Long-horizon            Short-horizon
       (180 days)               (10 days)
               │                  │
               ▼                  ▼
┌──────────────────────┐  ┌──────────────────────┐
│  HISTORICAL AGENT    │  │   TREND AGENT         │
│  2-layer GRU         │  │   1-layer GRU          │
│  64 units/layer      │  │   32 units             │
│  dropout = 0.2       │  │   dropout = 0.3        │
│                      │  │                        │
│  Output:             │  │  Output:               │
│  s_H ∈ [-1, +1]     │  │  s_C ∈ [-1, +1]       │
│  c_H ∈ [0, 1]       │  │  c_C ∈ [0, 1]         │
└────────┬─────────────┘  └────────┬───────────────┘
         │                          │
         └────────────┬─────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                META-MODEL FUSION                         │
│         Gradient-Boosted Decision Trees (XGBoost)        │
│                                                          │
│  Input:  s_H, c_H, s_C, c_C + interaction features      │
│  Output: P(BUY), P(HOLD), P(SELL)                       │
│                                                          │
│  Decision rule:                                          │
│    BUY   if P(BUY) − P(SELL) > τ_buy                   │
│    SELL  if P(SELL) − P(BUY) > τ_sell                  │
│    HOLD  otherwise (dead band)                           │
└───────────────────┬─────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│           RISK MANAGEMENT LAYER                          │
│  · Position size limits                                  │
│  · Volatility-scaled sizing                              │
│  · Drawdown circuit breaker → forces HOLD               │
└───────────────────┬─────────────────────────────────────┘
                    │
                    ▼
         BUY / HOLD / SELL Signal
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│          BACKTESTING ENGINE + DUAL EVALUATION            │
│  ML metrics: Accuracy, F1, Directional Accuracy          │
│  Finance: Sharpe, Sortino, Drawdown, Win Rate            │
└─────────────────────────────────────────────────────────┘
```

---

## 4. The Three Models — Deep Dive

### Model 1: Historical Analysis Agent (Long-Horizon GRU)

**Purpose:** Understand the long-term structural behaviour of a stock — where it has been, how volatile it is historically, and whether it is in a bull or bear regime.

**Architecture:** 2-layer Gated Recurrent Unit (GRU) neural network

| Parameter | Value |
|-----------|-------|
| Input window | 180 trading days (~9 months) |
| GRU layers | 2 |
| Units per layer | 64 |
| Dropout | 0.2 |
| Learning rate | 0.001 (Adam) |

**Input features (H_t vector):**
- Multi-horizon moving averages: 20, 50, 100, 200 day
- Moving average ratios (price/MA — shows over/under-bought)
- Long-run momentum: 21-day, 63-day, 126-day, 252-day returns
- Realized volatility: 21-day, 63-day annualised
- Maximum drawdown statistics: 90-day, 180-day
- RSI (14-day, 28-day)
- MACD, MACD signal, MACD histogram
- Bollinger Band position and width
- Volume ratio vs 20-day average
- On-Balance Volume (OBV)
- Relative strength vs NIFTY 50 benchmark
- Beta vs benchmark (63-day rolling)

**Outputs:**
- `s_H` ∈ [−1, +1] — Directional score (negative = bearish, positive = bullish)
- `c_H` ∈ [0, 1] — Confidence (how reliable this agent's signal is right now)

**Training loss:** Cross-entropy (direction) + Confidence calibration (punishes high-confidence wrong predictions)

---

### Model 2: Current Market Trend Agent (Short-Horizon GRU)

**Purpose:** Detect near-term price momentum, volume surges, and short-term volatility clustering. React quickly to regime changes.

**Architecture:** Lighter 1-layer GRU (deliberately smaller — less data, noisier signals)

| Parameter | Value |
|-----------|-------|
| Input window | 10 trading days (2 weeks) |
| GRU layers | 1 |
| Units | 32 |
| Dropout | 0.3 (heavier — to resist noise) |
| L2 weight decay | 0.0001 |
| Learning rate | 0.001 (Adam) |

**Input features (C_t vector):**
- Short-horizon momentum: 1-day, 3-day, 5-day, 10-day returns
- Short-term volatility: 5-day, 10-day annualised
- Linear slope of price over last 5 and 10 days
- Volume imbalance (recent volume vs 20-day average)
- Volume spike indicator
- ATR (Average True Range) — 7-day, 14-day
- RSI-7 (very short-term overbought/oversold)
- Stochastic oscillator %K and %D
- Rate of Change (ROC) — 3-day, 5-day
- Williams %R

**Why lighter?** Short-horizon dynamics have fewer data points, are noisier, and need to adapt faster. Heavier dropout prevents the model from memorising noise as pattern.

---

### Model 3: Meta-Model Fusion (XGBoost Gradient-Boosted Trees)

**Purpose:** Learn how to combine the two agents' signals intelligently — not with a fixed average, but with a trained function that knows when to trust each agent.

**Architecture:** Gradient-Boosted Decision Tree ensemble (XGBoost)

| Parameter | Value |
|-----------|-------|
| Algorithm | XGBoost (gradient-boosted trees) |
| Trees | 300 |
| Max depth | 4 |
| Learning rate | 0.05 |
| Subsample | 0.8 |
| Column subsample | 0.8 |

**Input features (11 dimensions):**

| Feature | Meaning |
|---------|---------|
| `s_H` | Historical Agent directional score |
| `c_H` | Historical Agent confidence |
| `s_C` | Trend Agent directional score |
| `c_C` | Trend Agent confidence |
| `s_H × c_H` | Weighted historical signal (score scaled by reliability) |
| `s_C × c_C` | Weighted trend signal (score scaled by reliability) |
| `avg_score` | Average of both scores |
| `disagreement` | Absolute difference between scores |
| `direction_agree` | Do both agents predict the same direction? |
| `mean_conf` | Average confidence of both agents |
| `min_conf` | Minimum confidence (joint uncertainty signal) |

**Why XGBoost and not another neural network?**
- Input is low-dimensional (11 features) — neural networks need large data
- Interactions between scores and confidences don't need to be monotonic
- Feature importance comes for free — explains why each decision was made
- Faster to train than a deep network at this input size

**Decision rule (dead band):**
```
IF  P(BUY) − P(SELL) > τ_buy   → BUY
IF  P(SELL) − P(BUY) > τ_sell  → SELL
ELSE                             → HOLD
```
The dead band keeps the system from trading on every small wiggle and paying unnecessary transaction costs.

---

## 5. Tech Stack

### Backend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| API framework | FastAPI (Python) | REST endpoints, background training tasks |
| Deep learning | PyTorch 2.15 (CPU) | GRU neural networks for both agents |
| Gradient boosting | XGBoost 3.4 | Meta-model fusion |
| Data fetching | yfinance 1.8 | NSE/BSE OHLCV data via Yahoo Finance |
| Technical indicators | TA-Lib (ta) | RSI, MACD, Bollinger, ATR, Stochastic etc. |
| Feature scaling | scikit-learn RobustScaler | IQR-based scaling (outlier-resistant) |
| Model serialisation | joblib + torch.save | Save/load trained model files |
| Database | Supabase (PostgreSQL) | Predictions, watchlist, training history |
| Web server | Uvicorn | ASGI server for FastAPI |

### Frontend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| UI framework | React 18 | Component-based UI |
| Build tool | Vite 5 | Fast dev server, optimised builds |
| Styling | Tailwind CSS 3 | Utility-first dark-theme design |
| Charts | Recharts 2 | Price chart, equity curve, pie charts |
| HTTP client | Axios | API calls to backend |
| Routing | React Router 6 | SPA navigation |
| Icons | Lucide React | UI icons |

### Infrastructure

| Component | Technology |
|-----------|-----------|
| Database | Supabase (hosted PostgreSQL) |
| Local dev | Vite proxy → localhost:8000 |
| Data source | Yahoo Finance (via yfinance) |

---

## 6. Features of the Application

### Dashboard
- Live watchlist with BUY/HOLD/SELL signals for all 10 tracked stocks
- Real-time price and % change for each stock
- Summary counts: how many BUY / SELL / HOLD signals right now

### Predict Page
- Search any NSE or BSE stock by name or symbol (typeahead suggestions)
- **1-year price chart** with candlestick volume and trend line
- **Historical Agent card:** directional score, confidence bar, probability donut
- **Trend Agent card:** same outputs from the short-horizon model
- **Meta-Model Fusion card:** final BUY/HOLD/SELL with confidence and risk metrics
- Feature importance chart showing what the XGBoost model relied on most
- Signal history table (all past predictions for that stock)
- Live price refreshes every 60 seconds

### Backtest Page
- Walk-forward portfolio simulation: train → validate → out-of-sample test
- Portfolio equity curve chart
- 8 financial performance metrics
- 5 ML classification metrics
- Comparison against NIFTY 50 benchmark

### Watchlist
- Add/remove any NSE or BSE stock
- Pre-seeded with 10 NIFTY 50 stocks

### How It Works
- Explains the full 3-model architecture from the IEEE paper
- Shows key paper results

---

## 7. How to Read the Price Chart

The price chart on the Predict page shows two layers of information:

### Blue Line — Closing Price (Primary)
- The **solid blue line** is the stock's **daily closing price** over the last 1 year
- It traces the full price journey: peaks, troughs, rallies, and crashes
- The **blue gradient fill** below the line makes it easier to see the overall trend direction
- Price scale is on the **right Y-axis** (shown in ₹k)
- Example: If the line moves up steeply from March to August and then dips, that means the stock rallied for 5 months and corrected

### Grey Bars — Trading Volume (Secondary)
- The **grey vertical bars** at the bottom of the chart represent the **daily trading volume**
- Taller grey bars = more shares traded that day = higher market interest or activity
- Volume is on the **left Y-axis** (shown in Millions)
- **Why volume matters:**
  - A big price move WITH high volume = strong, confirmed move (more trustworthy)
  - A big price move WITH low volume = weak, possibly temporary move
  - Volume spikes often appear around earnings, news, or major market events
  - The Trend Agent uses volume imbalance as a feature to detect these events

### X-axis — Dates
- Shows the date in `DD MMM` format (e.g., `15 Dec`, `02 Jan`)
- Reading left to right = oldest to most recent
- The rightmost point is today's or the most recent trading day's data

### Tooltip
- Hover over any point to see the exact closing price and volume for that day

---

## 8. How to Read the Backtest Results

The Backtest page simulates what would have happened if you had traded using StockSage AI's signals over the selected period, starting with ₹1,00,000.

### Portfolio Equity Curve Chart

The **blue line** in the equity curve shows your **portfolio value over time** during the backtest period.

- **Horizontal dashed line** = ₹1,00,000 starting capital (reference point)
- **Line above dashed** = you are in profit vs starting capital
- **Line below dashed** = you are at a loss vs starting capital
- **Steep drops** = periods where the model generated losing trades (or held through a falling stock)
- **Gradual rises** = periods where the model correctly called the direction and profited

The chart is generated by:
1. At each trading day, the model predicts BUY/HOLD/SELL
2. BUY → invest all available cash at next day's price
3. SELL → exit position at next day's price (net of 0.1% transaction cost)
4. HOLD → do nothing
5. Portfolio value = cash + (shares held × current price)

---

## 9. Key Results from the Paper

> *These results are from a controlled backtest on 20 US large-cap equities (Table V & VI of the IEEE paper). Indian stock results may vary.*

### Classification Metrics (Table V of the paper)

| Model | Accuracy | F1-Score | Directional Accuracy |
|-------|----------|----------|---------------------|
| Historical Agent Only | 54.2% | 0.550 | 53.8% |
| Trend Agent Only | 52.7% | 0.545 | 52.1% |
| Fixed-Weight Fusion (average) | 55.1% | 0.557 | 54.6% |
| Pooled-Feature Classifier | 53.9% | 0.542 | 53.3% |
| **Proposed Meta-Model (GBT)** | **58.4%** | **0.583** | **57.9%** |

> Random chance for a 3-class problem (BUY/HOLD/SELL) is ~33%. The Meta-Model achieves 58.4% — nearly double random chance.

### Financial Performance (Table VI of the paper)

| Strategy | Cum. Return | Sharpe | Sortino | Max DD | Win Rate | Profit Factor |
|----------|-------------|--------|---------|--------|----------|---------------|
| Buy-and-Hold | 31.4% | 0.61 | 0.79 | −24.8% | — | — |
| Historical Agent Only | 38.7% | 0.83 | 1.10 | −19.6% | 56.1% | 1.29 |
| Trend Agent Only | 29.5% | 0.66 | 0.84 | −22.3% | 53.9% | 1.16 |
| Fixed-Weight Fusion | 41.2% | 0.88 | 1.17 | −18.1% | 56.8% | 1.34 |
| **Meta-Model (GBT)** | **49.6%** | **1.05** | **1.42** | **−14.2%** | **59.4%** | **1.51** |

### What each metric means:

**Accuracy (58.4%):** Out of every 100 predictions, 58 correctly identified whether the stock would go up, down, or sideways next day.

**Cumulative Return (49.6%):** Starting with $100,000, the strategy turned it into $149,600 over the test period — 49.6% total growth.

**vs Buy-and-Hold (31.4%):** Simply buying and holding would have returned 31.4%. The Meta-Model earned ~18% more.

**Sharpe Ratio (1.05):** Risk-adjusted return. Any value above 1.0 is considered good. The higher, the better the return per unit of risk taken.

**Sortino Ratio (1.42):** Like Sharpe but only penalises downside volatility (bad movements), not all volatility. 1.42 means strong downside protection.

**Max Drawdown (−14.2%):** The worst peak-to-trough decline during the test period was 14.2%. Compare to Buy-and-Hold's −24.8% — the system protected against large losses.

**Win Rate (59.4%):** 59.4% of all executed trades were profitable.

**Profit Factor (1.51):** For every ₹1 lost on bad trades, the system earned ₹1.51 on good trades. Any value above 1.0 means more profits than losses.

---

## 10. Understanding Your Backtest Output

> *This section explains the specific numbers shown in the backtest screenshot for TCS.NS (2-year period)*

### Financial Performance Metrics

#### Cumulative Return: −14.11% | Benchmark: −1.07%
**What it means:** The strategy lost 14.11% of the starting ₹1,00,000 over this period (ending at ~₹85,893), while the NIFTY 50 benchmark only lost 1.07%.

**Why it underperforms here:** The model was trained on historical patterns that may not perfectly match TCS's behaviour in this specific 2-year window. This is normal — no model works perfectly on all periods. The paper's 49.6% result was on 20 carefully selected US stocks over a specific period.

#### Sharpe Ratio: −0.524 | Benchmark: −0.453
**What it means:** Sharpe ratio = (average return − risk-free rate) / volatility. A negative Sharpe means the strategy returned less than the Indian risk-free rate (6.5% T-bill). The benchmark also has a negative Sharpe in this period, indicating it was generally a difficult period for equities.

**Scale:** < 0 = poor | 0–1 = acceptable | > 1 = good | > 2 = excellent

#### Sortino Ratio: −0.627
**What it means:** Like Sharpe but only uses downside deviation (bad days) in the denominator. −0.627 means the strategy had more painful down-days relative to its average return in this period.

#### Max Drawdown: −30.67% | Benchmark: −15.77%
**What it means:** At its worst point during the backtest, the portfolio fell 30.67% from its peak value. This is the biggest loss you would have experienced if you had entered at the worst possible time.

**The gap vs benchmark:** The benchmark fell only 15.77% at worst. This suggests the model took on more risk in this period by holding through declines instead of selling.

#### Win Rate: +29.53%
**What it means:** Only 29.53% of trading days ended with the portfolio value higher than the previous day. This is low — meaning most days saw the portfolio value decline slightly.

**Important note:** Win rate measures daily portfolio returns, not individual trade outcomes. A HOLD day counts as a "loss day" if the stock price fell (even if no trade was made).

#### Profit Factor: 0.952
**What it means:** For every ₹1 lost, the strategy earned ₹0.95 — meaning total losses slightly exceeded total gains. Any value below 1.0 means the strategy lost money overall.

**Scale:** < 1.0 = net loss | 1.0–1.5 = breakeven/modest profit | > 1.5 = profitable | > 2.0 = very good

#### Annual Volatility: +21.31%
**What it means:** The portfolio's value moved up and down by an annualised 21.31% standard deviation. This is considered medium-high volatility for a large-cap stock strategy.

**Lower is more stable:** A volatility of 10% would mean much smoother equity curve. 21.31% means larger swings both up and down.

#### Final Value: ₹85,893 (from ₹1,00,000)
**What it means:** Starting with ₹1,00,000, the strategy ended with ₹85,893 — a loss of ₹14,107 over the 2-year backtest period.

---

### Classification Metrics (BUY/HOLD/SELL Accuracy)

These measure how accurately the model predicted the correct direction of next-day price movement.

#### Accuracy: 37.1%
The model correctly predicted BUY/HOLD/SELL 37.1% of the time on out-of-sample data.

> **Context:** Random chance = 33.3% (1 out of 3 for 3 classes). 37.1% is slightly above random but well below the paper's 58.4%. This is because:
> 1. The model was trained on a different stock (TCS) but possibly in a different market regime
> 2. Indian stocks behave differently from US stocks the paper trained on
> 3. 1-year training period is short — the paper used 7 years

#### Precision: 39.7%
When the model said "BUY" (or "SELL"), it was correct 39.7% of the time on average across all three classes.

#### Recall: 38.0%
Out of all the actual BUY opportunities (days when price went up), the model caught 38.0% of them.

#### F1-Score: 36.0%
Harmonic mean of Precision and Recall. A balanced measure of prediction quality. 36% indicates the model is struggling to find the right balance between being too aggressive and too conservative.

#### Directional Accuracy: 37.1%
The model predicted the correct direction (up/down/flat) 37.1% of the time — same as accuracy in this case.

> **Why these numbers are lower than the paper:** The paper's 58.4% was achieved on 20 US stocks with 7 years of training data. For Indian stocks with limited training data and different market dynamics, results will vary. The architecture is correct — retraining on more Indian market data would improve these numbers.

---

## 11. Existing Solutions & Comparison

### Traditional Rule-Based Systems

| System | Approach | Limitation |
|--------|----------|-----------|
| Moving Average Crossover | Buy when 50MA > 200MA | Only looks at trend, ignores volatility |
| RSI-based trading | Buy when RSI < 30, Sell > 70 | Single indicator, no confidence estimate |
| MACD signals | Trade on MACD crossovers | Lags the market, many false signals |
| Bollinger Band trading | Buy at lower band, sell at upper | Works in ranging markets, fails in trends |

**Weakness:** All use fixed rules, no learning, no adaptation to market regimes.

### Econometric Models

| Model | Approach | Limitation |
|-------|----------|-----------|
| ARIMA | Autoregressive integrated moving average | Assumes linear dynamics, normally distributed errors |
| GARCH | Generalised autoregressive conditional heteroskedasticity | Only models volatility, not direction |
| ARMA-GARCH | Combined model | Still linear, distributional assumptions violated in real markets (heavy tails, volatility clustering) |

**Weakness:** Real markets have heavy tails, volatility clustering, and non-linear dependencies that these models cannot capture.

### Machine Learning Approaches

| Approach | Example Systems | Limitation |
|----------|----------------|-----------|
| Single LSTM/GRU | Many academic papers | Single time horizon, no confidence estimation |
| Random Forest on features | Various fintech tools | No temporal memory, single horizon |
| RL trading agents | DDPG, PPO, SAC | Complex to train, unstable on real markets |
| Sentiment + price | FinBERT-based systems | Only adds news, single prediction model |

### Multi-Agent Existing Systems

| System | Approach | Gap |
|--------|----------|-----|
| MAMA [Kim & Lee, 2025] | Multi-asset, multi-agent RL across stocks/bonds/commodities | Splits across asset classes, not time horizons; outputs averaged (not learned fusion) |
| Sleipnir [Qian et al., 2026] | Multiple LLM agents with different investment philosophies | LLM-based, expensive; each agent has a different philosophy, not time horizon |
| STFT+RTSS [Roshanpour et al., 2025] | RL with Short-Time Fourier Transform for time-frequency features | Single RL agent, no multi-horizon decomposition |

### How StockSage AI Differs

```
Traditional bots:  Single horizon → Single model → Fixed signal
Existing multi-agent: Multiple assets/philosophies → Fixed-weight fusion
StockSage AI:  Dual horizon → Two specialised GRUs → LEARNED Meta-Model → Confidence-aware decision
```

**Three unique contributions:**
1. **Decompose by time** (not asset class or philosophy) — historical memory + current trend
2. **Learned fusion** — XGBoost learns when to trust each agent vs fixed averaging
3. **Confidence-aware** — both agents report how reliable they are; meta-model uses this to discount unreliable signals

---

## 12. Advantages of This Project

### Technical Advantages

| Feature | StockSage AI | Typical Single-Model Bot |
|---------|-------------|--------------------------|
| Time horizon | Dual (180-day + 10-day) | Single fixed window |
| Fusion method | Learned (XGBoost) | Fixed weight or simple average |
| Confidence estimation | Yes — per agent | No |
| Risk management | 3 controls (position limits, vol-scaling, circuit breaker) | Usually none |
| Evaluation | Dual: ML + Finance metrics | Usually only one type |
| Concept drift handling | Trend agent retrained more often | No adaptation |

### Performance Advantages (from the paper)

- **+18.2%** more cumulative return than Buy-and-Hold (49.6% vs 31.4%)
- **+10.6%** less maximum drawdown than Buy-and-Hold (−14.2% vs −24.8%)
- **+72%** better Sharpe ratio than Buy-and-Hold (1.05 vs 0.61)
- **+4.2%** accuracy improvement over best single agent (58.4% vs 54.2%)
- Outperforms fixed-weight fusion by 3.3% accuracy points

### Practical Advantages

- Works for any NSE or BSE stock (100+ company lookup table)
- Real-time live price via intraday 5-minute bars
- Searchable by company name ("Infosys", "HDFC Bank") or symbol ("TCS.NS")
- Full backtest with equity curve, financial metrics, and ML metrics
- Explainable: feature importance shows *why* the model made each decision
- Supabase-backed: predictions and watchlist persist across sessions

---

## 13. Future Scope

### Short-Term Improvements

| Improvement | Description | Expected Impact |
|-------------|-------------|-----------------|
| More Indian training data | Re-train on 10+ years of NSE data | Higher accuracy on Indian stocks |
| Larger default stock universe | Expand from 10 to 50 auto-trained NSE stocks | Better out-of-box experience |
| Intraday signals | Use 15-min/1-hour candles instead of daily | Faster signal generation |
| Automated retraining | Retrain each model every quarter on latest data | Adapts to regime changes |
| Hyperparameter optimisation | Bayesian optimisation for GRU window and dropout | 2–5% accuracy improvement |

### Medium-Term Extensions

| Feature | Description |
|---------|-------------|
| **News sentiment** | Feed FinBERT-processed news headlines into the Trend Agent to capture news-driven moves |
| **Macroeconomic features** | Add RBI policy rates, CPI, FII/DII flow data as additional Historical Agent inputs |
| **Options data** | Use Put-Call ratio and implied volatility as additional trend signals |
| **Portfolio optimisation** | Scale from single-stock signals to full portfolio allocation using mean-variance theory |
| **Paper trading** | Live order simulation with Angel One SmartAPI or Upstox API |

### Long-Term Vision

| Feature | Description |
|---------|-------------|
| **Soft Actor-Critic RL** | Replace the threshold-based decision rule with an entropy-regularised RL policy that optimises the full portfolio in continuous action space |
| **Explainable AI** | Generate per-decision reasoning traces (like Sleipnir's chain-of-thought) for transparency and regulatory compliance |
| **Multi-asset extension** | Apply the same dual-horizon framework across stocks, bonds, and commodities simultaneously |
| **Live deployment** | Full production deployment with real order execution, risk limits, and position management |
| **Mobile app** | React Native app for on-the-go signal monitoring with push notifications |

---

## 14. NSE & BSE Support

### NSE (National Stock Exchange)
Append `.NS` to the symbol:

| Company | NSE Ticker |
|---------|-----------|
| Tata Consultancy Services | `TCS.NS` |
| Reliance Industries | `RELIANCE.NS` |
| Infosys | `INFY.NS` |
| HDFC Bank | `HDFCBANK.NS` |
| ICICI Bank | `ICICIBANK.NS` |
| Titan Company | `TITAN.NS` |
| Bajaj Finance | `BAJFINANCE.NS` |
| Wipro | `WIPRO.NS` |

### BSE (Bombay Stock Exchange)
Append `.BO` to the symbol:

| Company | BSE Ticker |
|---------|-----------|
| Tata Consultancy Services | `TCS.BO` |
| Reliance Industries | `RELIANCE.BO` |
| Infosys | `INFY.BO` |

### How Search Works
You can search by:
- **Exact ticker:** `TCS.NS` → navigates immediately
- **Company name:** `"Infosys"`, `"HDFC Bank"`, `"Tata Motors"` → typeahead shows matches
- **Partial symbol:** `"TAT"` → shows Tata Steel, Tata Consumer, Tata Motors, Tata Power, TCS

### Benchmark
All relative performance calculations use **NIFTY 50** (`^NSEI`) as the benchmark — equivalent to how the paper used S&P 500 (SPY).

---

## 15. Disclaimer

> This system is built for **educational and research purposes** as a college major project implementing the methods described in the IEEE paper *"A Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis"* by S. Lingaiah et al., MLR Institute of Technology, Hyderabad.

> **This is not financial advice.** The predictions generated by this system should not be used to make real investment decisions. The backtest results shown are from a simulated environment with 0.1% transaction costs — real markets involve slippage, impact costs, and regime changes not captured in historical simulation.

> Accuracy of ~58% directional prediction (from the paper) means the model is **wrong ~42% of the time**. Past performance does not guarantee future results.

---

*Documentation last updated: December 2026*
*GitHub: https://github.com/ghanashyam06/stocksage-ai*
