-- ============================================================
-- StockSage AI — Supabase Schema
-- Run in: Supabase → SQL Editor → New query
-- ============================================================

-- ── predictions ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS public.predictions (
    id               BIGSERIAL PRIMARY KEY,
    ticker           TEXT NOT NULL,
    timestamp        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    current_price    NUMERIC,
    action           TEXT CHECK (action IN ('BUY', 'HOLD', 'SELL')),
    meta_confidence  NUMERIC,
    hist_score       NUMERIC,
    hist_confidence  NUMERIC,
    trend_score      NUMERIC,
    trend_confidence NUMERIC,
    regime_volatility NUMERIC,
    agents_agree     BOOLEAN,
    full_payload     JSONB
);
CREATE INDEX IF NOT EXISTS idx_predictions_ticker ON public.predictions(ticker);
CREATE INDEX IF NOT EXISTS idx_predictions_ts     ON public.predictions(timestamp DESC);

-- ── watchlist ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS public.watchlist (
    id       BIGSERIAL PRIMARY KEY,
    user_id  TEXT NOT NULL DEFAULT 'default',
    ticker   TEXT NOT NULL,
    name     TEXT,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, ticker)
);
CREATE INDEX IF NOT EXISTS idx_watchlist_user ON public.watchlist(user_id);

-- ── training_history ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS public.training_history (
    id         BIGSERIAL PRIMARY KEY,
    ticker     TEXT NOT NULL,
    trained_at TIMESTAMPTZ DEFAULT NOW(),
    metrics    JSONB
);
CREATE INDEX IF NOT EXISTS idx_training_ticker ON public.training_history(ticker);

-- ── backtest_results ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS public.backtest_results (
    id     BIGSERIAL PRIMARY KEY,
    ticker TEXT NOT NULL,
    run_at TIMESTAMPTZ DEFAULT NOW(),
    result JSONB
);
CREATE INDEX IF NOT EXISTS idx_backtest_ticker ON public.backtest_results(ticker);

-- ── model_files (NEW — persists trained models across Render restarts) ───────
CREATE TABLE IF NOT EXISTS public.model_files (
    id           BIGSERIAL PRIMARY KEY,
    ticker       TEXT NOT NULL,
    filename     TEXT NOT NULL,
    content_b64  TEXT NOT NULL,
    size_bytes   INTEGER,
    updated_at   TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (ticker, filename)
);
CREATE INDEX IF NOT EXISTS idx_model_files_ticker ON public.model_files(ticker);

-- ── RLS: allow all for anon + authenticated (demo app) ───────────────────────
ALTER TABLE public.predictions    ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.watchlist       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.training_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.backtest_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_files     ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "allow_all_predictions"  ON public.predictions;
DROP POLICY IF EXISTS "allow_all_watchlist"     ON public.watchlist;
DROP POLICY IF EXISTS "allow_all_training"      ON public.training_history;
DROP POLICY IF EXISTS "allow_all_backtest"      ON public.backtest_results;
DROP POLICY IF EXISTS "allow_all_model_files"   ON public.model_files;

CREATE POLICY "allow_all_predictions"  ON public.predictions
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);
CREATE POLICY "allow_all_watchlist"    ON public.watchlist
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);
CREATE POLICY "allow_all_training"     ON public.training_history
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);
CREATE POLICY "allow_all_backtest"     ON public.backtest_results
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);
CREATE POLICY "allow_all_model_files"  ON public.model_files
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);

-- ── Seed default watchlist ────────────────────────────────────────────────────
INSERT INTO public.watchlist (user_id, ticker, name) VALUES
  ('default', 'RELIANCE.NS',   'Reliance Industries'),
  ('default', 'TCS.NS',        'Tata Consultancy Services'),
  ('default', 'INFY.NS',       'Infosys'),
  ('default', 'HDFCBANK.NS',   'HDFC Bank'),
  ('default', 'ICICIBANK.NS',  'ICICI Bank'),
  ('default', 'HINDUNILVR.NS', 'Hindustan Unilever'),
  ('default', 'ITC.NS',        'ITC Limited'),
  ('default', 'SBIN.NS',       'State Bank of India'),
  ('default', 'BHARTIARTL.NS', 'Bharti Airtel'),
  ('default', 'KOTAKBANK.NS',  'Kotak Mahindra Bank')
ON CONFLICT (user_id, ticker) DO NOTHING;
