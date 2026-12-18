"""
Generate the StockSage AI Project Documentation Word document.
Font: Times New Roman
Heading 1: 16pt Bold
Heading 2: 14pt Bold
Body:      12pt Justified
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Page margins ──────────────────────────────────────────────────────────────
for section in doc.sections:
    section.top_margin    = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin   = Inches(1.25)
    section.right_margin  = Inches(1.25)

FONT = "Times New Roman"


# ── Helpers ───────────────────────────────────────────────────────────────────

def h1(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.bold = True
    run.font.name = FONT
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x6B)   # dark navy
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after  = Pt(4)
    # bottom border
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '8')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '1A1A6B')
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def h2(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.bold = True
    run.font.name = FONT
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(3)
    return p


def h3(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.bold = True
    run.italic = True
    run.font.name = FONT
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    return p


def body(text, bold_parts=None):
    """Add a justified 12pt Times New Roman paragraph."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(12)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.25 + level * 0.25)
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(12)
    return p


def numbered(text):
    p = doc.add_paragraph(style='List Number')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(12)
    return p


def add_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header row
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for para in hdr_cells[i].paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.bold = True
                run.font.name = FONT
                run.font.size = Pt(11)
        # Header shading
        tc = hdr_cells[i]._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), '1A1A6B')
        tcPr.append(shd)
        for para in hdr_cells[i].paragraphs:
            for run in para.runs:
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Data rows
    for ri, row in enumerate(rows):
        cells = table.rows[ri + 1].cells
        for ci, val in enumerate(row):
            cells[ci].text = str(val)
            for para in cells[ci].paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    run.font.name = FONT
                    run.font.size = Pt(11)
        # Alternate row shading
        if ri % 2 == 0:
            for ci in range(len(row)):
                tc = table.rows[ri + 1].cells[ci]._tc
                tcPr = tc.get_or_add_tcPr()
                shd = OxmlElement('w:shd')
                shd.set(qn('w:val'), 'clear')
                shd.set(qn('w:color'), 'auto')
                shd.set(qn('w:fill'), 'DDEEFF')
                tcPr.append(shd)

    # Column widths
    if col_widths:
        for row in table.rows:
            for i, cell in enumerate(row.cells):
                cell.width = Inches(col_widths[i])

    doc.add_paragraph()  # spacing after table
    return table


def divider():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)


def page_break():
    doc.add_page_break()


# ══════════════════════════════════════════════════════════════════════════════
# TITLE PAGE
# ══════════════════════════════════════════════════════════════════════════════

doc.add_paragraph()
doc.add_paragraph()
doc.add_paragraph()

title_p = doc.add_paragraph()
title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title_p.add_run("StockSage AI")
r.bold = True
r.font.name = FONT
r.font.size = Pt(28)
r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x6B)

sub_p = doc.add_paragraph()
sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub_p.add_run("A Multi-Agent Meta-Ensemble Framework for Stock Trading\nUsing Decoupled Trend and Historical Analysis")
r.bold = True
r.font.name = FONT
r.font.size = Pt(16)
r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

doc.add_paragraph()

inst_p = doc.add_paragraph()
inst_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = inst_p.add_run("Department of Computer Science and Engineering\nMLR Institute of Technology, Hyderabad")
r.font.name = FONT
r.font.size = Pt(13)

doc.add_paragraph()

auth_p = doc.add_paragraph()
auth_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = auth_p.add_run("Authors:\nS. Lingaiah (Guide)   |   Kodekandla Ghanashyam\nMamidi Rajashekar Harshit   |   Bhukya Nagaraju")
r.font.name = FONT
r.font.size = Pt(12)

doc.add_paragraph()
doc.add_paragraph()

date_p = doc.add_paragraph()
date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = date_p.add_run("December 2026")
r.font.name = FONT
r.font.size = Pt(12)
r.italic = True

page_break()


# ══════════════════════════════════════════════════════════════════════════════
# 1. PROJECT OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

h1("1. Project Overview")

body(
    "StockSage AI is a full-stack intelligent stock trading signal system that implements the multi-agent "
    "meta-ensemble framework described in an IEEE research paper published by MLR Institute of Technology, "
    "Hyderabad. The system takes a fundamentally different approach from traditional single-model trading bots "
    "by splitting the prediction problem across two distinct time horizons — one agent studies long-term "
    "structural patterns while another monitors short-term momentum — and a third model (the Meta-Model) "
    "learns to fuse their outputs into a final calibrated trading decision."
)

body(
    "The application is designed for Indian equity markets and supports all stocks listed on the National Stock "
    "Exchange (NSE) and Bombay Stock Exchange (BSE). The system produces three types of signals in real time:"
)

add_table(
    ["Signal", "Colour", "Meaning"],
    [
        ["BUY",  "Green",  "The fused model believes the stock is likely to go up — consider entering a long position"],
        ["SELL", "Red",    "The fused model believes the stock is likely to fall — consider exiting or staying out"],
        ["HOLD", "Amber",  "The model is uncertain or the two agents disagree — wait for a clearer signal"],
    ],
    col_widths=[1.0, 1.0, 4.5]
)


# ══════════════════════════════════════════════════════════════════════════════
# 2. PROBLEM STATEMENT
# ══════════════════════════════════════════════════════════════════════════════

h1("2. Problem Statement")

body(
    "Most automated trading systems rely on a single model trained on a single time horizon. This creates a "
    "fundamental and unavoidable trade-off in financial time-series prediction:"
)

bullet("Train on long windows → captures structural market regimes (volatility, momentum, mean reversion) but reacts slowly to sudden regime changes.")
bullet("Train on short windows → reacts quickly to new trends but takes whipsaw losses when markets become choppy, and is heavily affected by transient noise.")

body(
    "Additionally, concept drift — the constant change in the statistical distribution of market data — "
    "means no single fixed horizon is optimal at all times. Some market periods are dominated by sudden "
    "volatile moves (favouring short-term signals), while others reward long-term memory. Classical methods "
    "such as ARIMA and GARCH assume linear dynamics and normally distributed shocks, both of which are "
    "routinely violated in real markets due to heavy tails, volatility clustering, and non-stationarity."
)

body(
    "Machine learning and deep learning break free of distributional assumptions but introduce their own "
    "challenges: overfitting and concept drift. The data is difficult to interpret, and single-model "
    "approaches lack the ability to quantify their own reliability. Our solution addresses all three problems: "
    "dual-horizon decomposition, learned fusion, and per-agent confidence estimation."
)


# ══════════════════════════════════════════════════════════════════════════════
# 3. SYSTEM ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════

h1("3. System Architecture")

body(
    "The system is built as a pipeline of six sequential stages, as described in Section IV-H of the IEEE paper:"
)

numbered("Historical market data (OHLCV) is fetched from Yahoo Finance via yfinance.")
numbered("Feature engineering constructs two parallel feature vectors — one per time horizon.")
numbered("The Historical Analysis Agent (long-horizon GRU) processes the 180-day feature vector.")
numbered("The Current Market Trend Agent (short-horizon GRU) processes the 10-day feature vector.")
numbered("Each agent emits a directional score and a confidence value. The Meta-Model (XGBoost) fuses all four numbers into a final BUY/HOLD/SELL probability distribution.")
numbered("A Risk Management Layer applies position limits, volatility-scaled sizing, and a drawdown circuit breaker before the signal is finalised.")

body(
    "A Backtesting Engine then simulates the resulting trading decisions over historical data, and a "
    "Performance and Risk Analysis module reports both machine-learning classification metrics and "
    "finance-specific risk-adjusted metrics side by side."
)

doc.add_paragraph()
h2("3.1  Data Flow Diagram")
body("Market Data → Feature Engineering → [Historical Agent || Trend Agent] → Meta-Model Fusion → Risk Layer → Signal → Backtesting → Dual Evaluation")


# ══════════════════════════════════════════════════════════════════════════════
# 4. THE THREE MODELS
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("4. The Three Models — Deep Dive")

# 4.1
h2("4.1  Model 1: Historical Analysis Agent")

body(
    "The Historical Analysis Agent is responsible for understanding the long-term structural behaviour of "
    "a stock — its dominant trend, historical volatility regime, momentum characteristics, and valuation "
    "relative to the broader market benchmark (NIFTY 50). It reads a 180-day rolling window of features "
    "and produces a directional score and a confidence estimate."
)

h3("Architecture")
add_table(
    ["Parameter", "Value"],
    [
        ["Model type",    "Gated Recurrent Unit (GRU)"],
        ["Layers",        "2 stacked GRU layers"],
        ["Units per layer","64"],
        ["Input window",  "180 trading days (~9 months)"],
        ["Dropout",       "0.2"],
        ["Optimiser",     "Adam, lr = 0.001"],
        ["Training loss", "Cross-entropy (direction) + Confidence calibration penalty"],
    ],
    col_widths=[2.5, 4.0]
)

h3("Input Features (H_t vector — 27 dimensions)")
add_table(
    ["Feature Group", "Features Included"],
    [
        ["Moving Averages",         "20, 50, 100, 200-day MAs; MA ratios (price/MA)"],
        ["Long-run Momentum",       "21-day, 63-day, 126-day, 252-day returns"],
        ["Realized Volatility",     "21-day, 63-day annualised standard deviation of log-returns"],
        ["Drawdown Statistics",     "90-day and 180-day maximum drawdown"],
        ["Momentum Oscillators",    "RSI-14, RSI-28"],
        ["Trend Indicators",        "MACD, MACD Signal, MACD Histogram"],
        ["Volatility Bands",        "Bollinger Band %B position, Bollinger Band width"],
        ["Volume Features",         "Volume ratio vs 20-day average, On-Balance Volume (OBV)"],
        ["Benchmark Relative",      "Relative strength vs NIFTY 50, 63-day rolling Beta"],
    ],
    col_widths=[2.2, 4.3]
)

h3("Outputs")
bullet("s_H ∈ [−1, +1] — Directional score (negative = bearish signal, positive = bullish signal)")
bullet("c_H ∈ [0, 1] — Confidence (how reliable this agent's signal is at this moment)")

# 4.2
h2("4.2  Model 2: Current Market Trend Agent")

body(
    "The Current Market Trend Agent monitors near-term price momentum, volume surges, rate of change, "
    "and short-term volatility clustering. It is deliberately built lighter than the Historical Agent — "
    "shorter lookback, fewer units, heavier dropout — because short-horizon dynamics have fewer data "
    "points and are noisier. The model uses an L2 weight decay penalty in addition to dropout to "
    "suppress noise-driven false positives."
)

h3("Architecture")
add_table(
    ["Parameter", "Value"],
    [
        ["Model type",    "Gated Recurrent Unit (GRU)"],
        ["Layers",        "1 (single layer — lighter by design)"],
        ["Units",         "32"],
        ["Input window",  "10 trading days (2 weeks)"],
        ["Dropout",       "0.3 (heavier to resist short-term noise)"],
        ["L2 penalty",    "Weight decay = 0.0001"],
        ["Optimiser",     "Adam, lr = 0.001"],
        ["Scheduler",     "Cosine Annealing"],
    ],
    col_widths=[2.5, 4.0]
)

h3("Input Features (C_t vector — 20 dimensions)")
add_table(
    ["Feature Group", "Features Included"],
    [
        ["Short-horizon Momentum",  "1-day, 3-day, 5-day, 10-day price returns"],
        ["Short-term Volatility",   "5-day, 10-day annualised volatility"],
        ["Price Slope",             "Linear regression slope over last 5 and 10 days"],
        ["Volume",                  "Volume imbalance (5-day vs 20-day), Volume spike indicator"],
        ["ATR",                     "Average True Range — 7-day, 14-day"],
        ["Oscillators",             "RSI-7, Stochastic %K and %D, Rate of Change (3d, 5d)"],
        ["Williams %R",             "10-day Williams %R"],
    ],
    col_widths=[2.2, 4.3]
)

# 4.3
page_break()
h2("4.3  Model 3: Meta-Model Fusion (XGBoost)")

body(
    "The Meta-Model is the real novelty of this framework. It is a compact fusion function that takes the "
    "four agent outputs — two directional scores and two confidence values — along with seven interaction "
    "features, and returns a probability distribution over {BUY, HOLD, SELL}. Rather than using a fixed "
    "weighting rule (like simple averaging), the Meta-Model learns which combination of agent signals "
    "is most predictive under different market conditions."
)

h3("Why XGBoost (Gradient-Boosted Trees)?")
bullet("Input is low-dimensional (11 features) — neural networks need large data, trees work well at this scale.")
bullet("Interactions between scores and confidences are non-monotonic — trees capture these naturally.")
bullet("Feature importance comes for free — explains every decision (transparency requirement).")
bullet("Faster to train than deep networks at this input size.")
bullet("Robust to outliers — better than a linear model for financial data.")

h3("Architecture")
add_table(
    ["Parameter", "Value"],
    [
        ["Algorithm",         "XGBoost (gradient-boosted decision trees)"],
        ["Number of trees",   "300"],
        ["Maximum depth",     "4"],
        ["Learning rate",     "0.05"],
        ["Subsample ratio",   "0.8"],
        ["Column subsample",  "0.8"],
        ["Objective",         "multi:softprob (3-class probability output)"],
        ["Metric",            "mlogloss (multi-class log loss)"],
    ],
    col_widths=[2.5, 4.0]
)

h3("Input Features (11 dimensions)")
add_table(
    ["Feature", "Meaning"],
    [
        ["s_H",             "Historical Agent directional score"],
        ["c_H",             "Historical Agent confidence"],
        ["s_C",             "Trend Agent directional score"],
        ["c_C",             "Trend Agent confidence"],
        ["s_H × c_H",       "Weighted historical signal — score scaled by its own reliability"],
        ["s_C × c_C",       "Weighted trend signal — score scaled by its own reliability"],
        ["avg_score",       "Simple average of both directional scores"],
        ["disagreement",    "Absolute difference |s_H − s_C| — agents in conflict flag"],
        ["direction_agree", "Boolean: do both agents predict the same direction?"],
        ["mean_conf",       "Average confidence of both agents"],
        ["min_conf",        "Minimum confidence — joint uncertainty signal (most important feature)"],
    ],
    col_widths=[1.8, 4.7]
)

h3("Decision Rule (Dead Band)")
body(
    "The fused probability distribution is converted to an action using two tuned thresholds τ_buy and "
    "τ_sell. The dead band between them prevents the system from trading on every small fluctuation in "
    "the continuous probability score and from paying unnecessary transaction costs:"
)
bullet("BUY   if  P(BUY) − P(SELL) > τ_buy")
bullet("SELL  if  P(SELL) − P(BUY) > τ_sell")
bullet("HOLD  otherwise (dead band — no trade)")


# ══════════════════════════════════════════════════════════════════════════════
# 5. COMPLETE TECH STACK
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("5. Complete Technology Stack")

body(
    "StockSage AI is built using a modern, open-source, full-stack architecture. The technology choices "
    "were made to match the requirements described in the IEEE paper — PyTorch for the GRU neural networks, "
    "XGBoost for the Meta-Model, yfinance for legitimate market data, and React for an interactive frontend. "
    "The diagram below summarises the complete stack layer by layer."
)

h2("5.1  Full-Stack Architecture Overview")

add_table(
    ["Layer", "Technology", "Version", "Role in the System"],
    [
        ["Data Layer",          "Yahoo Finance (yfinance)",      "1.8.0",   "Primary market data source — NSE/BSE daily OHLCV, live intraday prices, company metadata"],
        ["Data Layer",          "Supabase (PostgreSQL)",          "2.34",    "Relational database — stores predictions, watchlist, training history, backtest results"],
        ["Data Processing",     "pandas",                         "3.1.2",   "Time-series DataFrames, rolling windows, feature computation, date alignment"],
        ["Data Processing",     "NumPy",                          "2.5.5",   "Numerical arrays, matrix operations, sequence building for GRU input"],
        ["Data Processing",     "SciPy",                          "1.18.1",  "Statistical functions used in volatility and risk metric calculations"],
        ["Feature Engineering", "TA (ta-lib Python)",             "0.11.0",  "Technical indicators: RSI, MACD, Bollinger Bands, ATR, Stochastic, Williams %R, OBV"],
        ["Feature Engineering", "scikit-learn RobustScaler",      "1.10.0",  "IQR-based feature normalisation — outlier-resistant scaling (Section IV-B of paper)"],
        ["Model 1",             "PyTorch GRU",                    "2.15 CPU","Historical Analysis Agent — 2-layer GRU, 64 units, 180-day window"],
        ["Model 2",             "PyTorch GRU",                    "2.15 CPU","Current Trend Agent — 1-layer GRU, 32 units, 10-day window"],
        ["Model 3",             "XGBoost",                        "3.4.1",   "Meta-Model Fusion — gradient-boosted trees, 300 estimators, depth 4"],
        ["Model Persistence",   "joblib + torch.save",            "1.6.0",   "Save/load trained model weights and scikit-learn scalers to disk"],
        ["API Framework",       "FastAPI",                         "0.168.1", "REST API — 17 endpoints for predict, train, backtest, watchlist, search, live quote"],
        ["Web Server",          "Uvicorn (ASGI)",                 "0.57.0",  "Runs the FastAPI application; supports async background training tasks"],
        ["HTTP Client",         "httpx",                          "0.28.1",  "Async HTTP — used by supabase-py for all database API calls"],
        ["Config",              "python-dotenv",                  "1.2.4",   "Loads Supabase credentials and environment variables from .env file"],
        ["Frontend Framework",  "React",                          "18.2.0",  "Component-based UI — Dashboard, Predict, Backtest, Watchlist, How It Works pages"],
        ["Build Tool",          "Vite",                           "5.4.21",  "Development server with HMR; production build with code splitting"],
        ["Styling",             "Tailwind CSS",                   "3.4.0",   "Utility-first CSS — dark theme, responsive layout, custom brand colours"],
        ["Charts",              "Recharts",                       "2.10.0",  "Price chart (Area + Bar), equity curve (Line), probability donut (Pie)"],
        ["HTTP Client (FE)",    "Axios",                          "1.6.0",   "API calls from browser to FastAPI backend (/predict, /backtest, etc.)"],
        ["Routing",             "React Router",                   "6.21.0",  "Client-side SPA navigation between pages"],
        ["Icons",               "Lucide React",                   "0.363.0", "UI icons for navigation, action badges, status indicators"],
        ["Runtime",             "Python",                         "3.12",    "Backend runtime — all ML models, API, and data processing"],
        ["Runtime",             "Node.js",                        "20.x",    "Frontend build runtime — npm, Vite"],
    ],
    col_widths=[1.5, 1.8, 0.9, 3.3]
)

h2("5.2  Technology Stack Diagram")

body(
    "The following table shows how each technology connects within the system, from raw market data "
    "through to the final BUY/HOLD/SELL signal displayed in the browser:"
)

add_table(
    ["Layer", "Components", "Direction"],
    [
        ["📊 Data Sources",
         "Yahoo Finance API (yfinance) → NSE/BSE OHLCV daily + live intraday\n"
         "Supabase PostgreSQL → predictions, watchlist, history",
         "↓ fetched by backend"],
        ["⚙️  Feature Engineering",
         "pandas DataFrames → log returns, rolling windows\n"
         "scikit-learn RobustScaler → IQR normalisation\n"
         "ta library → 15+ technical indicators (RSI, MACD, ATR, Stochastic…)",
         "↓ two feature vectors H_t and C_t"],
        ["🧠 AI Models",
         "Model 1: PyTorch GRU (2-layer, 64u, 180d) → s_H, c_H\n"
         "Model 2: PyTorch GRU (1-layer, 32u, 10d) → s_C, c_C\n"
         "Model 3: XGBoost GBT (300 trees, depth 4) → P(BUY), P(HOLD), P(SELL)",
         "↓ probability distribution"],
        ["🛡️  Risk Layer",
         "Position size limits + Volatility-scaled sizing + Drawdown circuit breaker",
         "↓ final signal"],
        ["🔌 Backend API",
         "FastAPI (Python 3.12) + Uvicorn ASGI server\n"
         "17 REST endpoints: /predict, /backtest, /watchlist, /quote, /train…\n"
         "httpx + supabase-py for Supabase reads/writes",
         "↓ JSON over HTTP"],
        ["🖥️  Frontend",
         "React 18 + Vite 5 + Tailwind CSS 3\n"
         "Recharts (price chart, equity curve, donut chart)\n"
         "Axios (API calls) + React Router (SPA navigation)\n"
         "Lucide React (icons)",
         "→ Browser at localhost:3000"],
        ["💾 Database",
         "Supabase (hosted PostgreSQL)\n"
         "Tables: predictions, watchlist, training_history, backtest_results\n"
         "Row-level security enabled; service role key for backend writes",
         "↔ read/write"],
    ],
    col_widths=[1.5, 4.0, 2.0]
)

h2("5.3  Backend API Endpoints")

body(
    "FastAPI exposes 17 REST endpoints that the React frontend calls via Axios. All routes are "
    "prefixed with /api:"
)

add_table(
    ["Method", "Endpoint", "Description"],
    [
        ["GET",    "/api/health",                     "Health check — confirms backend is running"],
        ["GET",    "/api/quote/{ticker}",              "Live intraday price from Yahoo Finance 5-min bars"],
        ["GET",    "/api/predict/{ticker}",            "Full 3-model prediction: runs all 3 agents + meta-model, saves to Supabase"],
        ["POST",   "/api/train",                       "Background training job: trains all 3 models for a ticker, saves to disk"],
        ["GET",    "/api/train/status/{ticker}",       "Check whether saved model files exist for a ticker"],
        ["GET",    "/api/backtest/{ticker}",           "Walk-forward backtest: batch GRU inference + XGBoost + portfolio simulation"],
        ["GET",    "/api/stocks/search?q=",            "Search by company name or symbol with fuzzy matching"],
        ["GET",    "/api/stocks/suggestions?q=",       "Fast typeahead — returns top 8 matches from NSE symbol table"],
        ["GET",    "/api/stocks/ohlcv/{ticker}",       "OHLCV data for price chart (up to 500 candles)"],
        ["GET",    "/api/stocks/info/{ticker}",        "Company metadata: name, sector, market cap, exchange"],
        ["GET",    "/api/watchlist",                   "Fetch all stocks in the user's watchlist from Supabase"],
        ["POST",   "/api/watchlist",                   "Add a ticker to the watchlist"],
        ["DELETE", "/api/watchlist/{ticker}",          "Remove a ticker from the watchlist"],
        ["GET",    "/api/history/{ticker}",            "Last N predictions for a ticker from Supabase"],
        ["GET",    "/api/backtest-history/{ticker}",   "Past backtest runs for a ticker"],
        ["GET",    "/api/stocks/default",              "Returns the 20-stock default NIFTY 50 watchlist"],
        ["GET",    "/api/auto-train-status",           "Returns which tickers have trained models on disk"],
    ],
    col_widths=[0.7, 2.6, 4.2]
)

h2("5.4  Development Environment")

add_table(
    ["Tool", "Purpose"],
    [
        ["VS Code / Kiro IDE",         "Code editor with AI-assisted development"],
        ["Git + GitHub",               "Version control — repository: github.com/ghanashyam06/stocksage-ai"],
        ["Python 3.12 venv",           "Isolated Python environment for all backend dependencies"],
        ["npm 10.x",                   "Node.js package manager for frontend dependencies"],
        ["Supabase Dashboard",         "Database management, SQL editor, table viewer, RLS policy configuration"],
        ["Postman / FastAPI Docs",     "API testing at http://localhost:8000/api/docs (auto-generated by FastAPI)"],
    ],
    col_widths=[2.2, 5.3]
)


# ══════════════════════════════════════════════════════════════════════════════
# 6. TOOLS, APIs, AND DATA SOURCES
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("6. Tools, APIs, and Data Sources")

h2("5.1  Data Source — Yahoo Finance via yfinance")

body(
    "All market data is fetched using yfinance, an open-source Python library that wraps the Yahoo Finance "
    "public API. Yahoo Finance is one of the most widely used and cited data sources in academic financial "
    "research, including papers published in IEEE Access, the Journal of Finance, and the Journal of "
    "Portfolio Management. The data is legitimate, publicly available, and free for research use."
)

add_table(
    ["Attribute", "Details"],
    [
        ["Library",          "yfinance 1.8.0 (Python)"],
        ["Source",           "Yahoo Finance (finance.yahoo.com) — public market data endpoint"],
        ["Data type",        "Daily OHLCV (Open, High, Low, Close, Volume) with auto-adjustment for splits and dividends"],
        ["NSE tickers",      "Append .NS suffix (e.g., TCS.NS, RELIANCE.NS, INFY.NS)"],
        ["BSE tickers",      "Append .BO suffix (e.g., TCS.BO, RELIANCE.BO)"],
        ["Benchmark",        "^NSEI (NIFTY 50 index) — used as relative strength benchmark"],
        ["History available","Up to 10+ years of daily data for major NSE/BSE stocks"],
        ["Live quotes",      "fast_info property returns current intraday price (refreshed from Yahoo)"],
        ["Cost",             "Free — no API key required"],
        ["Legitimacy",       "Yahoo Finance is used in peer-reviewed research; yfinance is cited in IEEE, ACM, and arXiv papers"],
    ],
    col_widths=[2.0, 4.5]
)

h3("Why Yahoo Finance is a Legitimate Source")
body(
    "Yahoo Finance aggregates data from licensed exchange feeds (NSE, BSE, NYSE, NASDAQ) and distributes "
    "historical OHLCV data through its public API. The data undergoes corporate action adjustments "
    "(splits, dividends, bonus issues) through Yahoo's auto-adjust mechanism, ensuring price continuity. "
    "It is used as the primary data source in thousands of academic and industry research papers. The "
    "yfinance Python wrapper (developed by Ran Aroussi) is the most widely used financial data library "
    "in Python with over 12,000 GitHub stars and citations in peer-reviewed IEEE publications."
)

h2("5.2  Backend Tools and APIs")

add_table(
    ["Tool / Library", "Version", "Purpose", "Legitimacy / Source"],
    [
        ["FastAPI",        "0.168",  "REST API framework — provides all backend endpoints (/predict, /backtest, /watchlist, etc.)", "Apache 2.0 licence; used by Uber, Netflix, Microsoft"],
        ["Uvicorn",        "0.57",   "ASGI web server — runs the FastAPI application", "BSD licence; standard Python ASGI server"],
        ["PyTorch",        "2.15",   "Deep learning framework — builds and trains GRU neural networks for both agents", "BSD licence; developed by Meta AI Research"],
        ["XGBoost",        "3.4",    "Gradient-boosted trees — implements the Meta-Model fusion layer", "Apache 2.0; from Chen & Guestrin (SIGKDD 2016)"],
        ["scikit-learn",   "1.10",   "RobustScaler for IQR-based feature normalisation; classification metrics", "BSD licence; standard ML toolkit"],
        ["yfinance",       "1.8",    "Yahoo Finance API wrapper — fetches NSE/BSE OHLCV data and live prices", "Apache 2.0; widely cited in IEEE papers"],
        ["TA (ta-lib)",    "0.11",   "Technical analysis library — computes RSI, MACD, Bollinger, ATR, Stochastic", "MIT licence; standard TA library"],
        ["pandas",         "3.1",    "Data manipulation — DataFrames for time-series feature engineering", "BSD licence; industry standard"],
        ["NumPy",          "2.5",    "Numerical arrays — matrix operations for sequence building", "BSD licence; fundamental scientific Python"],
        ["SciPy",          "1.18",   "Statistical functions — used in volatility and risk computations", "BSD licence; standard scientific library"],
        ["joblib",         "1.6",    "Model serialisation — saves and loads sklearn scalers and metadata", "BSD licence"],
        ["supabase-py",    "2.34",   "Supabase Python client — connects to PostgreSQL for predictions, watchlist, training history", "MIT licence; official Supabase SDK"],
        ["python-dotenv",  "1.2",    "Environment variable management — loads Supabase credentials from .env file", "BSD licence"],
        ["httpx",          "0.28",   "Async HTTP client — used by supabase-py for API calls", "BSD licence"],
        ["python-docx",    "1.2",    "Word document generation — used to create this documentation file", "MIT licence"],
    ],
    col_widths=[1.5, 0.7, 3.0, 2.0]
)

h2("5.3  Frontend Tools")

add_table(
    ["Tool", "Version", "Purpose"],
    [
        ["React",             "18.2",  "Component-based UI framework — all pages and components"],
        ["Vite",              "5.4",   "Build tool and development server with hot reload"],
        ["Tailwind CSS",      "3.4",   "Utility-first CSS framework — dark-theme design system"],
        ["Recharts",          "2.10",  "React charting library — price chart, equity curve, probability pie charts"],
        ["Axios",             "1.6",   "HTTP client — makes API calls from browser to FastAPI backend"],
        ["React Router",      "6.21",  "Client-side routing — navigates between Dashboard, Predict, Backtest pages"],
        ["Lucide React",      "0.363", "Icon library — UI icons for navigation, badges, indicators"],
        ["date-fns",          "3.3",   "Date formatting utility"],
    ],
    col_widths=[1.8, 0.8, 4.9]
)

h2("5.4  Database — Supabase (PostgreSQL)")

body(
    "Supabase is an open-source Firebase alternative built on top of PostgreSQL. It provides a hosted "
    "relational database with a REST API, real-time subscriptions, and row-level security. All project "
    "data is stored in four tables:"
)

add_table(
    ["Table", "Data Stored"],
    [
        ["predictions",       "Every BUY/HOLD/SELL signal generated: ticker, price, action, confidence, scores, timestamp"],
        ["watchlist",         "User's stock watchlist — ticker symbols and display names"],
        ["training_history",  "Record of model training runs: ticker, date trained, accuracy metrics"],
        ["backtest_results",  "Backtest simulation results: Sharpe, Sortino, drawdown, equity curve"],
    ],
    col_widths=[2.0, 4.5]
)


# ══════════════════════════════════════════════════════════════════════════════
# 6. APPLICATION FEATURES
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("7. Application Features")

h2("6.1  Dashboard")
bullet("Live watchlist showing BUY/HOLD/SELL signals for all 10 tracked NIFTY 50 stocks")
bullet("Real-time price and percentage change for each stock")
bullet("Summary signal counts: how many BUY / SELL / HOLD signals across the watchlist")
bullet("Quick stock search bar with typeahead suggestions")

h2("6.2  Predict Page")
bullet("Search any NSE or BSE stock by name (e.g., 'Infosys', 'HDFC Bank') or symbol (e.g., 'TCS.NS')")
bullet("1-year price history chart with daily closing price (blue line) and trading volume (grey bars)")
bullet("Live price refreshed from intraday 5-minute bars — updates every 60 seconds")
bullet("Historical Agent card: directional score, confidence bar, BUY/HOLD/SELL probability donut chart")
bullet("Trend Agent card: same outputs from the short-horizon model")
bullet("Meta-Model Fusion card: final BUY/HOLD/SELL with confidence, decision margin, risk metrics")
bullet("Feature importance bar chart: shows which of the 11 input features drove the Meta-Model's decision")
bullet("Signal history table: all past predictions for the stock with timestamps and confidence levels")

h2("6.3  Backtest Page")
bullet("Walk-forward portfolio simulation: out-of-sample only, no look-ahead")
bullet("Portfolio equity curve chart showing ₹1,00,000 starting capital over time")
bullet("8 financial performance metrics: Cumulative Return, Sharpe, Sortino, Max Drawdown, Win Rate, Profit Factor, Volatility, Final Value")
bullet("5 ML classification metrics: Accuracy, Precision, Recall, F1-Score, Directional Accuracy")
bullet("NIFTY 50 benchmark comparison for all financial metrics")

h2("6.4  Watchlist")
bullet("Add or remove any NSE/BSE stock")
bullet("Pre-seeded with 10 NIFTY 50 stocks across sectors: Technology, Finance, Energy, Consumer, Telecom")

h2("6.5  How It Works")
bullet("Plain-English explanation of the 3-model architecture")
bullet("Key results from the IEEE paper with comparison tables")


# ══════════════════════════════════════════════════════════════════════════════
# 7. HOW TO READ THE CHARTS
# ══════════════════════════════════════════════════════════════════════════════

h1("8. How to Read the Charts")

h2("7.1  Price History Chart (Predict Page)")

body(
    "The price chart on the Predict page shows two layers of information plotted against the same "
    "time axis (X-axis = dates, covering approximately 1 year of trading days)."
)

h3("Blue Line — Daily Closing Price (Primary Indicator)")
body(
    "The solid blue line represents the stock's daily closing price — the final traded price at the end "
    "of each market session. It traces the full price journey over the past year: uptrends, downtrends, "
    "rallies, corrections, and consolidations. The blue gradient fill below the line makes the overall "
    "direction easier to perceive at a glance. The price scale is shown on the right Y-axis in Indian "
    "Rupees (₹k = thousands of rupees)."
)
body(
    "The rightmost point of the blue line is the most recent trading day's closing price (or the current "
    "intraday price if the market is open and live price is active). A 'Live price active' badge in the "
    "top-right corner of the chart confirms that intraday data is being used."
)

h3("Grey Vertical Bars — Daily Trading Volume (Secondary Indicator)")
body(
    "The grey vertical bars behind the price line represent the daily trading volume — the total number "
    "of shares traded during that session. Volume is measured on the left Y-axis in Millions (M). Taller "
    "grey bars indicate higher activity on that day. Volume is an important confirming indicator:"
)
bullet("A strong price move with HIGH volume = confirmed institutional participation, more trustworthy signal")
bullet("A strong price move with LOW volume = weak move, possibly temporary or driven by thin liquidity")
bullet("Volume spikes often coincide with earnings announcements, news events, or FII/DII activity")
bullet("The Trend Agent uses the 5-day volume imbalance and volume spike indicator as features")

h3("X-Axis — Dates")
body(
    "The X-axis shows dates in DD MMM format (e.g., 15 Dec, 02 Jan). Reading left to right means moving "
    "from oldest to most recent data. The tick spacing adjusts automatically based on the total number "
    "of data points so the labels remain readable."
)

h2("7.2  Portfolio Equity Curve Chart (Backtest Page)")

body(
    "The equity curve on the Backtest page shows the simulated portfolio value over time, starting from "
    "₹1,00,000. The blue line and grey volume bars have the same meaning as above, but the Y-axis now "
    "represents portfolio value rather than stock price."
)
bullet("Horizontal dashed line = ₹1,00,000 starting capital (reference baseline)")
bullet("Blue line above dashed line = strategy is in profit relative to starting capital")
bullet("Blue line below dashed line = strategy is at a net loss relative to starting capital")
bullet("Steep drops in the line = periods where the model held through price declines or made losing trades")
bullet("Gradual rises in the line = periods where the model correctly called the direction")
bullet("Flat sections = HOLD periods where no trades were executed (portfolio value tracks the held stock)")


# ══════════════════════════════════════════════════════════════════════════════
# 8. KEY RESULTS FROM THE PAPER
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("9. Key Results from the IEEE Paper")

body(
    "The following results are from the controlled walk-forward backtest described in the IEEE paper, "
    "conducted on 20 large-capitalisation US equities across five GICS sectors (Technology, Financials, "
    "Healthcare, Consumer Discretionary, and Energy). The test period was January 2023 – December 2024 "
    "(2 years, out-of-sample). These numbers are reported for architecture comparison purposes — Indian "
    "stock results may differ."
)

h2("8.1  Classification Metrics (Table V of the Paper)")

add_table(
    ["Model", "Accuracy (%)", "Precision", "Recall", "F1-Score", "Dir. Accuracy (%)"],
    [
        ["Historical Agent Only",    "54.2", "0.552", "0.548", "0.550", "53.8"],
        ["Trend Agent Only",         "52.7", "0.531", "0.560", "0.545", "52.1"],
        ["Fixed-Weight Fusion",      "55.1", "0.559", "0.556", "0.557", "54.6"],
        ["Pooled-Feature Classifier","53.9", "0.545", "0.540", "0.542", "53.3"],
        ["Meta-Model GBT (Ours)",    "58.4", "0.588", "0.579", "0.583", "57.9"],
    ],
    col_widths=[2.2, 1.1, 0.9, 0.9, 0.9, 1.3]
)

body(
    "Random chance for a 3-class problem (BUY / HOLD / SELL) is 33.3%. The proposed Meta-Model "
    "achieves 58.4% — a 4.2 percentage point improvement over the best single agent (Historical Agent "
    "at 54.2%) and 3.3 points better than naive fixed-weight fusion."
)

h2("8.2  Financial Performance (Table VI of the Paper)")

add_table(
    ["Strategy", "Cum. Return (%)", "Sharpe", "Sortino", "Max DD (%)", "Win Rate (%)", "Profit Factor"],
    [
        ["Buy-and-Hold",           "31.4", "0.61", "0.79", "−24.8", "—",   "—"   ],
        ["Historical Agent Only",  "38.7", "0.83", "1.10", "−19.6", "56.1","1.29"],
        ["Trend Agent Only",       "29.5", "0.66", "0.84", "−22.3", "53.9","1.16"],
        ["Fixed-Weight Fusion",    "41.2", "0.88", "1.17", "−18.1", "56.8","1.34"],
        ["Meta-Model GBT (Ours)",  "49.6", "1.05", "1.42", "−14.2", "59.4","1.51"],
    ],
    col_widths=[2.1, 1.3, 0.9, 0.9, 1.0, 1.1, 1.0]
)

h2("8.3  What Each Metric Means")

add_table(
    ["Metric", "Paper Value", "Plain-English Meaning"],
    [
        ["Accuracy",          "58.4%",   "58 out of 100 BUY/HOLD/SELL predictions were correct (vs 33% random)"],
        ["Cumulative Return",  "49.6%",   "Starting with $100,000, the strategy grew it to $149,600 over the test period"],
        ["vs Buy-and-Hold",    "+18.2%",  "Simply holding the stock returned 31.4%. The model earned 18.2% more"],
        ["Sharpe Ratio",       "1.05",    "Risk-adjusted return. Any value above 1.0 is considered good by practitioners"],
        ["Sortino Ratio",      "1.42",    "Like Sharpe but only penalises downward movements — shows strong downside protection"],
        ["Max Drawdown",       "−14.2%",  "Worst peak-to-trough loss was 14.2%, vs 24.8% for Buy-and-Hold — 10 points less pain"],
        ["Win Rate",           "59.4%",   "59.4% of all executed trades were profitable"],
        ["Profit Factor",      "1.51",    "For every ₹1 lost on bad trades, the system earned ₹1.51 on good trades"],
    ],
    col_widths=[1.6, 1.3, 4.5]
)


# ══════════════════════════════════════════════════════════════════════════════
# 9. YOUR BACKTEST OUTPUT EXPLAINED
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("10. Understanding the Backtest Output (TCS.NS — 2 Year Period)")

body(
    "The following section provides a plain-English explanation of each metric shown in the backtest "
    "screenshot for TCS.NS with a 2-year simulation period, starting capital of ₹1,00,000, and "
    "0.1% transaction cost per trade."
)

h2("9.1  Financial Performance Metrics")

add_table(
    ["Metric", "Value", "Benchmark", "Explanation"],
    [
        ["Cumulative Return",   "−14.11%", "−1.07%",  "The strategy lost ₹14,110 over 2 years. The NIFTY 50 only lost 1.07% in the same period — indicating a difficult period for TCS specifically. The model took more concentrated positions than the index."],
        ["Sharpe Ratio",        "−0.524",  "−0.453",  "Negative Sharpe means the strategy returned less than the Indian risk-free rate (6.5% T-bill). Both strategy and benchmark were negative in this period. Scale: <0 = poor, 0–1 = acceptable, >1 = good, >2 = excellent."],
        ["Sortino Ratio",       "−0.627",  "N/A",     "Worse than Sharpe because the strategy had more painful down-days relative to its average return. Only downside deviation is penalised here (unlike Sharpe which penalises all volatility)."],
        ["Max Drawdown",        "−30.67%", "−15.77%", "At its worst, the portfolio fell 30.67% from its peak value. The benchmark fell only 15.77%. This gap suggests the model held through TCS declines instead of exiting."],
        ["Win Rate",            "+29.53%", "N/A",     "Only 29.53% of portfolio-value days ended higher than the previous day. Note: this measures daily portfolio returns (not individual trade outcomes) — a HOLD day on a falling stock counts as a 'loss day'."],
        ["Profit Factor",       "0.952",   "N/A",     "For every ₹1 lost, the strategy earned ₹0.95. Any value below 1.0 means total losses exceed total gains. Scale: <1.0 = net loss, 1.0–1.5 = modest profit, >1.5 = good, >2.0 = excellent."],
        ["Annual Volatility",   "+21.31%", "N/A",     "The portfolio value fluctuated by 21.31% annualised standard deviation — medium-high for a large-cap stock strategy. Lower volatility means a smoother equity curve."],
        ["Final Value",         "₹85,893", "₹1,00,000","Starting with ₹1,00,000, the strategy ended with ₹85,893 — a loss of ₹14,107 over the 2-year backtest period for this specific stock and time window."],
    ],
    col_widths=[1.5, 0.9, 1.0, 4.1]
)

h2("9.2  Classification Metrics — BUY/HOLD/SELL Accuracy")

add_table(
    ["Metric", "Value", "Explanation"],
    [
        ["Accuracy",             "37.1%",  "The model correctly predicted the direction (BUY/HOLD/SELL) 37.1% of the time on out-of-sample data. This is above random chance (33.3%) but below the paper's 58.4%."],
        ["Precision",            "39.7%",  "When the model predicted BUY (or SELL), it was correct 39.7% of the time on average across all three classes."],
        ["Recall",               "38.0%",  "Out of all actual BUY opportunities (days when price went up), the model caught 38.0% of them."],
        ["F1-Score",             "36.0%",  "Harmonic mean of Precision and Recall. 36% indicates the model is finding it hard to balance between catching true opportunities and avoiding false signals."],
        ["Directional Accuracy", "37.1%",  "The model predicted the correct direction 37.1% of the time — same as accuracy in this output."],
    ],
    col_widths=[1.6, 0.9, 5.0]
)

h2("9.3  Why Results Differ from the Paper (58.4% vs 37.1%)")

body(
    "The gap between the paper's 58.4% and the observed 37.1% on TCS.NS is expected and explained by "
    "four factors:"
)
numbered("Training data: The paper trained on 7 years of US equity data (2015–2021). Our models were trained on a shorter window of Indian market data, which has different volatility regimes and corporate action patterns.")
numbered("Market structure: NSE stocks have different trading dynamics from US stocks — different market hours (9:15 AM – 3:30 PM IST), T+1 settlement, different FII/DII patterns, and event risk around RBI policy decisions.")
numbered("Stock-specific: TCS is a large-cap IT stock highly correlated with US tech sentiment and INR/USD exchange rates — factors not captured in the current feature set.")
numbered("Test period: The 2-year period used for backtesting may coincide with a regime where the trained patterns do not generalise well (e.g., a sideways or range-bound period after a strong trend).")

body(
    "The architecture is correct and validated by the paper. Retraining on more Indian market data, adding "
    "macroeconomic features (RBI rates, FII flows), and including sector-specific indicators would bring "
    "the accuracy closer to the paper's benchmark."
)


# ══════════════════════════════════════════════════════════════════════════════
# 10. EXISTING SOLUTIONS & COMPARISON
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("11. Existing Solutions and Comparison")

h2("10.1  Traditional Rule-Based Systems")

add_table(
    ["System", "Approach", "Limitation"],
    [
        ["Moving Average Crossover", "Buy when 50-day MA crosses above 200-day MA", "Lags the market; only captures trend, ignores volatility and confidence"],
        ["RSI-Based Trading",        "Buy when RSI < 30 (oversold), Sell when > 70 (overbought)", "Single indicator, no confidence estimate, fails in strong trending markets"],
        ["MACD Signals",             "Trade on MACD line crossovers with signal line", "Lags price action; generates many false signals in choppy markets"],
        ["Bollinger Band Trading",   "Buy at lower band, sell at upper band", "Works in ranging markets, fails catastrophically in trending regimes"],
    ],
    col_widths=[2.0, 2.3, 3.2]
)

h2("10.2  Econometric Models")

add_table(
    ["Model", "Approach", "Limitation"],
    [
        ["ARIMA",       "Autoregressive integrated moving average for price forecasting", "Assumes linear dynamics; normally distributed errors — both violated in real markets"],
        ["GARCH",       "Models time-varying volatility (heteroskedasticity)", "Only models volatility, not price direction; cannot capture trend"],
        ["ARMA-GARCH",  "Combined model for return mean and variance", "Still linear; heavy tail events (crashes, rallies) are systematically underestimated"],
    ],
    col_widths=[1.5, 2.5, 3.5]
)

h2("10.3  Existing Multi-Agent Systems (from the Paper's Literature Review)")

add_table(
    ["System", "Scope", "Decision Fusion", "Gap vs Our Approach"],
    [
        ["MAMA [Kim & Lee, 2025, IEEE Access]",    "Multi-asset, multi-agent RL (stocks, bonds, commodities)", "RL aggregation (learned)", "Splits across asset classes, not time horizons; outputs averaged, not confidence-weighted"],
        ["Sleipnir [Qian et al., 2026, IEEE Access]", "Multiple LLM agents with different investment philosophies", "Leader-agent synthesis", "LLM-based (expensive); each agent has a different philosophy, not a different time horizon; no dedicated fusion model"],
        ["STFT+RL [Roshanpour et al., 2025]",      "Multi-asset RL with time-frequency features (STFT)", "Single RL agent (no fusion)", "Single RL agent; no multi-horizon decomposition; no confidence estimation"],
        ["DSS ARMA-GARCH [Tudor & Sova, 2024]",    "Single asset, rolling window econometric", "Not applicable (single model)", "Linear dynamics only; no confidence; no multi-agent"],
        ["Uncertainty-Aware RL [Enkhsaikhan, 2024]","Single portfolio, risk-constrained RL", "RL policy with cost network", "Single model; decomposes uncertainty types (aleatoric/epistemic) but not time horizons"],
    ],
    col_widths=[1.8, 1.6, 1.4, 2.7]
)

h2("10.4  How StockSage AI Differs")

body(
    "Three specific gaps in the existing literature are addressed by this project, as identified in "
    "Section II of the IEEE paper:"
)
numbered("What gets combined: Prior multi-agent systems combine different asset classes (MAMA) or different investment philosophies (Sleipnir). We decompose a single security into long-horizon history versus short-horizon current trend — a unique split not explored before.")
numbered("How decisions are fused: Existing systems either have no fusion step or use fixed rules (averaging). Our Meta-Model is a trained function that learns when to trust each agent asymmetrically — something a fixed weight can never do.")
numbered("Evaluation protocol: Prior work reports either ML metrics OR financial metrics, rarely both. We use a single protocol that reports both side by side, following the recommendation in [Roshanpour et al., 2025].")


# ══════════════════════════════════════════════════════════════════════════════
# 11. ADVANTAGES
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("12. Advantages of This Project")

h2("11.1  Technical Advantages")

add_table(
    ["Feature", "StockSage AI", "Typical Single-Model Bot"],
    [
        ["Time horizon",         "Dual (180-day + 10-day)",               "Single fixed window"],
        ["Fusion method",        "Learned XGBoost function",              "Fixed weight or simple average"],
        ["Confidence estimation","Yes — per agent, per prediction",       "No"],
        ["Risk management",      "3 controls: position limits, vol-scaling, circuit breaker", "Usually absent"],
        ["Evaluation",           "Dual: ML metrics + Finance metrics",    "Usually only one type"],
        ["Concept drift handling","Trend agent retrained more frequently", "No adaptation"],
        ["Explainability",       "Feature importance from XGBoost",       "Black box"],
        ["Indian market support","NSE .NS + BSE .BO — 100+ stocks",       "Usually US-centric"],
    ],
    col_widths=[2.0, 2.5, 3.0]
)

h2("11.2  Performance Advantages (from the Paper)")

add_table(
    ["Metric", "Meta-Model", "Buy-and-Hold", "Improvement"],
    [
        ["Cumulative Return", "49.6%", "31.4%", "+18.2 percentage points"],
        ["Max Drawdown",      "−14.2%","−24.8%","10.6 percentage points less loss"],
        ["Sharpe Ratio",      "1.05",  "0.61",  "+72% better risk-adjusted return"],
        ["Sortino Ratio",     "1.42",  "0.79",  "+80% better downside-adjusted return"],
        ["Win Rate",          "59.4%", "N/A",   "59.4% of trades profitable"],
        ["Accuracy",          "58.4%", "N/A",   "+4.2 points vs best single agent (54.2%)"],
    ],
    col_widths=[2.0, 1.4, 1.4, 2.7]
)

h2("11.3  Practical Advantages")
bullet("Works for any Indian NSE or BSE stock — not limited to a watchlist (100+ company name lookup)")
bullet("Real-time live price via intraday 5-minute bars — price updates every 60 seconds during market hours")
bullet("Search by company name in English — no need to know the exact ticker symbol")
bullet("Full backtest with equity curve, 8 financial metrics, and 5 ML metrics on demand")
bullet("Explainable predictions — feature importance chart shows exactly which signals drove each decision")
bullet("Persistent storage in Supabase — all predictions and watchlist data saved across sessions")
bullet("Free data source — no paid API keys required; Yahoo Finance is free for research")


# ══════════════════════════════════════════════════════════════════════════════
# 12. FUTURE SCOPE
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("13. Future Scope")

h2("12.1  Short-Term Improvements (Next 6 Months)")

add_table(
    ["Improvement", "Description", "Expected Impact"],
    [
        ["More Indian training data",   "Retrain on 10+ years of NSE OHLCV data with Indian market-specific features (FII/DII flows, Nifty VIX, sectoral indices)", "Higher directional accuracy on Indian stocks — expected improvement from ~37% to ~50%+"],
        ["Larger auto-trained universe","Expand from 10 to 50 auto-trained NSE stocks covering all NIFTY 50 companies", "Better out-of-box experience; no 'Train Now' for major stocks"],
        ["Intraday signals",            "Use 15-minute and 1-hour candles instead of daily bars for intraday traders", "Faster signal generation; useful for day trading and swing trading"],
        ["Hyperparameter optimisation", "Bayesian optimisation (Optuna) for GRU window size, dropout, and XGBoost depth", "2–5% accuracy improvement with minimal code changes"],
        ["Automated quarterly retraining","Retrain each model on the latest 3 months of data every quarter", "Adapts to market regime changes (e.g., post-election, rate cycle shifts)"],
    ],
    col_widths=[1.8, 2.7, 3.0]
)

h2("12.2  Medium-Term Extensions (6–18 Months)")

add_table(
    ["Feature", "Description"],
    [
        ["News sentiment integration",  "Feed FinBERT-processed news headlines and social media sentiment into the Trend Agent. When news drives an abrupt regime shift, the Current Trend Agent especially benefits from this additional signal."],
        ["Macroeconomic features",      "Add RBI repo rate, CPI, WPI, USD/INR exchange rate, FII/DII net buy-sell data, and Nifty VIX (India's fear index) as inputs to the Historical Agent."],
        ["Options market data",          "Use Put-Call ratio, implied volatility surface, and open interest as additional trend signals — options often lead equity price moves."],
        ["Portfolio optimisation",       "Scale from single-stock signals to full portfolio allocation using Markowitz mean-variance theory and Soft Actor-Critic RL for position sizing across multiple stocks simultaneously."],
        ["Angel One SmartAPI integration","Connect to Angel One SmartAPI (free for account holders) for real-time WebSocket tick data and paper trading order simulation for NSE and BSE stocks."],
        ["Alert system",                 "Email/WhatsApp/Telegram notifications when a monitored stock's signal changes from HOLD to BUY or SELL, with confidence above a user-set threshold."],
    ],
    col_widths=[2.0, 5.5]
)

h2("12.3  Long-Term Vision")

add_table(
    ["Feature", "Description"],
    [
        ["Soft Actor-Critic RL",         "Replace the threshold-based decision rule with an entropy-regularised reinforcement learning policy (SAC) that optimises the full portfolio in continuous action space — the natural next step described in the paper's conclusion."],
        ["Explainable AI (XAI)",          "Generate per-decision reasoning traces — turning each BUY/SELL/HOLD into an auditable chain of thought ('The Historical Agent is bearish because 252-day return = −12%, but the Trend Agent sees a bullish RSI-7 divergence with high volume') — following Sleipnir's interpretability approach."],
        ["Graph Neural Network extension","Use hypergraph convolutions (like MAMA) to model relational dependencies between stocks within the same sector — capturing contagion effects (e.g., if HDFC Bank gets a BUY signal, ICICI Bank often follows)."],
        ["Mobile application",            "React Native iOS/Android app for on-the-go signal monitoring with push notifications, portfolio tracking, and voice-activated stock queries."],
        ["Live trading deployment",       "Full production deployment with real order execution, risk limits, circuit breakers, compliance logging, and regulatory reporting — moving from research to a production quantitative trading system."],
    ],
    col_widths=[2.0, 5.5]
)


# ══════════════════════════════════════════════════════════════════════════════
# 13. NSE & BSE SUPPORT
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("14. NSE and BSE Support")

h2("13.1  Ticker Format")

body(
    "Yahoo Finance (via yfinance) uses exchange suffixes to distinguish between NSE and BSE listings:"
)

add_table(
    ["Exchange", "Suffix", "Example — TCS", "Example — Reliance"],
    [
        ["NSE (National Stock Exchange)", ".NS", "TCS.NS",       "RELIANCE.NS"],
        ["BSE (Bombay Stock Exchange)",   ".BO", "TCS.BO",       "RELIANCE.BO"],
        ["NIFTY 50 Index",                "^NSEI","^NSEI (benchmark)", "—"],
    ],
    col_widths=[2.5, 0.8, 1.5, 1.7]
)

h2("13.2  How the Search Bar Works")

bullet("Type a company name: 'Infosys', 'HDFC Bank', 'Tata Motors' — typeahead dropdown appears with matches")
bullet("Type a partial symbol: 'TAT' shows Tata Steel, Tata Consumer, Tata Motors, Tata Power, TCS")
bullet("Type an exact ticker: 'TCS.NS' or 'TCS.BO' — navigates directly without needing Search")
bullet("Press Enter or click Search — goes to top suggestion automatically")

h2("13.3  Pre-Seeded Watchlist (10 NIFTY 50 Stocks)")

add_table(
    ["Company", "NSE Ticker", "Sector"],
    [
        ["Reliance Industries",       "RELIANCE.NS",   "Energy / Conglomerate"],
        ["Tata Consultancy Services", "TCS.NS",        "Information Technology"],
        ["Infosys",                   "INFY.NS",        "Information Technology"],
        ["HDFC Bank",                 "HDFCBANK.NS",   "Financial Services"],
        ["ICICI Bank",                "ICICIBANK.NS",  "Financial Services"],
        ["Hindustan Unilever",        "HINDUNILVR.NS", "FMCG"],
        ["ITC Limited",               "ITC.NS",         "FMCG"],
        ["State Bank of India",       "SBIN.NS",        "Financial Services"],
        ["Bharti Airtel",             "BHARTIARTL.NS", "Telecom"],
        ["Kotak Mahindra Bank",       "KOTAKBANK.NS",  "Financial Services"],
    ],
    col_widths=[2.5, 1.5, 2.5]
)


# ══════════════════════════════════════════════════════════════════════════════
# 14. REFERENCES
# ══════════════════════════════════════════════════════════════════════════════

page_break()
h1("15. References")

body("[1] X. Qian, S. Chen, and Z. Sun, 'Sleipnir: Multi-agent based stock operator framework with interpretability,' IEEE Access, early access, 2026, doi: 10.1109/ACCESS.2026.3664216.")
body("[2] S.-H. Kim and K.-H. Lee, 'Multi-asset multi-agent reinforcement learning for portfolio management,' IEEE Access, vol. 13, pp. 194456–194474, 2025.")
body("[3] R. Roshanpour, M. Parsanejad, and M. S. Pishvaee, 'Reinforcement learning in multi-asset trading: Integrating temporal-frequency features and novel risk-adaptability indices,' IEEE Access, vol. 13, pp. 195016–195030, 2025.")
body("[4] C. Tudor and R. Sova, 'Enhancing trading decisions in financial markets: An algorithmic trading framework with continual mean-variance optimization, window presetting, and controlled early-stopping,' IEEE Access, vol. 12, pp. 87633–87644, 2024.")
body("[5] B. Enkhsaikhan and O. Jo, 'Uncertainty-aware reinforcement learning for portfolio optimization,' IEEE Access, vol. 12, pp. 166553–166563, 2024.")
body("[6] B. Gasperov and Z. Kostanjcar, 'Market making with signals through deep reinforcement learning,' IEEE Access, vol. 9, pp. 61611–61622, 2021.")
body("[7] T. Chen and C. Guestrin, 'XGBoost: A scalable tree boosting system,' in Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining, 2016, pp. 785–794.")
body("[8] S. Hochreiter and J. Schmidhuber, 'Long short-term memory,' Neural Computation, vol. 9, no. 8, pp. 1735–1780, 1997.")
body("[9] W. F. Sharpe, 'The Sharpe ratio,' Journal of Portfolio Management, vol. 21, no. 1, pp. 49–58, 1994.")
body("[10] H. M. Markowitz, 'Portfolio selection,' The Journal of Finance, vol. 7, no. 1, pp. 77–91, 1952.")
body("[11] F. A. Sortino and L. N. Price, 'Performance measurement in a downside risk framework,' Journal of Investing, vol. 3, no. 3, pp. 59–64, 1994.")
body("[12] D. H. Wolpert, 'Stacked generalization,' Neural Networks, vol. 5, no. 2, pp. 241–259, 1992.")
body("[13] Yahoo Finance API — https://finance.yahoo.com (accessed December 2026)")
body("[14] yfinance Python library — https://github.com/ranaroussi/yfinance (Apache 2.0 Licence)")
body("[15] Supabase — https://supabase.com (open-source PostgreSQL platform)")
body("[16] FastAPI framework — https://fastapi.tiangolo.com (Sebastián Ramírez, MIT Licence)")


# ══════════════════════════════════════════════════════════════════════════════
# 15. DISCLAIMER
# ══════════════════════════════════════════════════════════════════════════════

h1("16. Disclaimer")

body(
    "This system is built for educational and research purposes as a college major project, implementing "
    "the methods described in the IEEE paper 'A Multi-Agent Meta-Ensemble Framework for Stock Trading "
    "Using Decoupled Trend and Historical Analysis' by S. Lingaiah, Kodekandla Ghanashyam, Mamidi "
    "Rajashekar Harshit, and Bhukya Nagaraju — MLR Institute of Technology, Hyderabad."
)

body(
    "This is not financial advice. The predictions generated by this system should not be used to make "
    "real investment decisions. The backtest results are from a simulated environment with 0.1% transaction "
    "costs — real markets involve slippage, impact costs, bid-ask spreads, and regime changes not captured "
    "in historical simulation. Accuracy of approximately 58% directional prediction (from the paper on US "
    "equities) means the model is wrong approximately 42% of the time. Past performance does not "
    "guarantee future results."
)


# ══════════════════════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════════════════════

out = "/home/shyam/Desktop/A Multi-Agent Meta-Ensemble Framework for Stock Trading Using Decoupled Trend and Historical Analysis/stocksage-ai/StockSage_AI_Project_Documentation.docx"
doc.save(out)
print(f"Saved: {out}")
